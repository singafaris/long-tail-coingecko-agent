"""CoinGecko live client (the core data source of this agent).

Live mode requires COINGECKO_API_KEY in the environment (.env). The key
is sent as the `x-cg-demo-api-key` header and is never logged.

Endpoints used (CoinGecko API v3):
- GET /search/trending                      -> trending coins
- GET /coins/markets?vs_currency=usd&ids=   -> price / mcap / volume
- GET /onchain/networks/solana/trending_pools -> Solana DEX pools
  (liquidity + pool age for long-tail tokens)

Holder concentration is not available on the free/demo tier for most
tokens, so live snapshots pass top10_holder_pct=None and the scorer
flags it as unknown instead of pretending.

Graceful degradation: the onchain trending-pools endpoint may not be
included in a given API key's tier (or may be rate-limited / down).
That must not kill the whole run. `solana_trending_pools()` therefore
catches its own CoinGeckoError, records a human-readable warning in
`client.warnings`, and returns an empty list; the caller continues
with trending + markets data and surfaces the warning in the report.
Pool liquidity/age for that run are then unknown, never invented.
The core endpoints (trending, markets) still raise on failure: without
them there is no live report worth writing.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from .scoring import TokenSnapshot

BASE_URL = "https://api.coingecko.com/api/v3"


class CoinGeckoError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class CoinGeckoClient:
    def __init__(self, api_key: str | None = None, timeout: float = 20.0):
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY", "")
        self.timeout = timeout
        # Non-fatal data-completeness warnings (e.g. onchain endpoint
        # unavailable on this tier). The CLI prints these and embeds
        # them in the report so missing data is visible, not silent.
        self.warnings: list[str] = []
        if not self.api_key:
            raise CoinGeckoError(
                "COINGECKO_API_KEY is not set. Claim the free hackathon key, "
                "put it in .env (see .env.example), or run with --fixture."
            )

    def _get(self, path: str, params: dict | None = None) -> dict | list:
        url = BASE_URL + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(url, headers={
            "accept": "application/json",
            "x-cg-demo-api-key": self.api_key,
            "user-agent": "long-tail-coingecko-agent/0.1",
        })
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise CoinGeckoError(
                f"CoinGecko HTTP {exc.code} on {path}", status_code=exc.code
            ) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise CoinGeckoError(f"CoinGecko request failed on {path}: {exc}") from exc

    def trending_ids(self, limit: int = 7) -> list[str]:
        data = self._get("/search/trending")
        coins = data.get("coins", []) if isinstance(data, dict) else []
        return [c["item"]["id"] for c in coins[:limit] if c.get("item", {}).get("id")]

    def markets(self, coin_ids: list[str]) -> list[TokenSnapshot]:
        if not coin_ids:
            return []
        data = self._get("/coins/markets", {
            "vs_currency": "usd",
            "ids": ",".join(coin_ids),
            "price_change_percentage": "24h",
        })
        snapshots = []
        for row in data if isinstance(data, list) else []:
            snapshots.append(TokenSnapshot(
                symbol=str(row.get("symbol", "?")).upper(),
                name=str(row.get("name", "?")),
                price_usd=float(row.get("current_price") or 0),
                market_cap_usd=float(row.get("market_cap") or 0),
                volume_24h_usd=float(row.get("total_volume") or 0),
                # /coins/markets has no DEX liquidity and no launch date.
                # Mark both unknown: the scorer gives neutral points and
                # flags them, instead of reading a placeholder 0 as
                # "no liquidity" or an invented age as track record.
                liquidity_usd=0.0,
                liquidity_known=False,
                age_days=0.0,
                age_known=False,
                price_change_24h_pct=float(row.get("price_change_percentage_24h") or 0),
                top10_holder_pct=None,
                source="coingecko-live",
            ))
        return snapshots

    def solana_trending_pools(self, limit: int = 10) -> list[TokenSnapshot]:
        """Long-tail Solana pools: liquidity + pool age from CoinGecko Onchain.

        Fallback contract: if this endpoint is unavailable for any
        reason (tier does not include it, rate limit, network error,
        malformed payload), record a warning and return [] so the run
        continues on trending + markets data alone. The warning says
        what is missing; no pool numbers are invented to fill the gap.
        """
        try:
            data = self._get("/onchain/networks/solana/trending_pools",
                             {"include": "base_token"})
        except CoinGeckoError as exc:
            detail = (f"HTTP {exc.status_code}" if exc.status_code
                      else "request failed")
            self.warnings.append(
                f"CoinGecko onchain trending pools unavailable ({detail}); "
                "continuing with trending + markets data only. Solana pool "
                "liquidity and pool age are unknown for this run — if this "
                "persists, the endpoint may not be included in this API "
                "key's tier."
            )
            return []
        rows = data.get("data", []) if isinstance(data, dict) else []
        now = datetime.now(timezone.utc)
        snapshots = []
        for row in rows[:limit]:
            attrs = row.get("attributes", {})
            created = attrs.get("pool_created_at")
            age_days = 0.0
            age_known = False
            if created:
                try:
                    born = datetime.fromisoformat(created.replace("Z", "+00:00"))
                    age_days = max(0.0, (now - born).total_seconds() / 86400)
                    age_known = True
                except ValueError:
                    age_known = False
            snapshots.append(TokenSnapshot(
                symbol=str(attrs.get("name", "?")).split("/")[0].strip().upper() or "?",
                name=str(attrs.get("name", "?")),
                price_usd=float(attrs.get("base_token_price_usd") or 0),
                market_cap_usd=float(attrs.get("market_cap_usd")
                                     or attrs.get("fdv_usd") or 0),
                volume_24h_usd=float((attrs.get("volume_usd") or {}).get("h24") or 0),
                liquidity_usd=float(attrs.get("reserve_in_usd") or 0),
                liquidity_known=attrs.get("reserve_in_usd") is not None,
                age_days=age_days,
                age_known=age_known,
                price_change_24h_pct=float(
                    (attrs.get("price_change_percentage") or {}).get("h24") or 0),
                top10_holder_pct=None,
                source="coingecko-onchain-live",
            ))
        if not snapshots:
            self.warnings.append(
                "CoinGecko onchain trending pools returned no pools; "
                "continuing with trending + markets data only. Solana pool "
                "liquidity and pool age are unknown for this run."
            )
        return snapshots
