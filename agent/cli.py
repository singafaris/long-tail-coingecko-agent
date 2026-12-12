"""CLI entry point.

Examples
--------
Offline demo (no API key, labelled fixture data):
    python3 -m agent.cli --fixture --wallet demo --out reports/sample-report.md

Live CoinGecko trending + Solana pools (needs COINGECKO_API_KEY in .env):
    python3 -m agent.cli --live --wallet <your-solana-address>

Live, specific coins:
    python3 -m agent.cli --live --ids solana,bonk
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .coingecko import CoinGeckoClient, CoinGeckoError
from .fixtures import FIXTURE_TOKENS, FIXTURE_WALLET
from .report import render_report
from .scoring import score_token
from .solana import SolanaError, check_wallet


def load_dotenv(path: Path = Path(".env")) -> None:
    """Tiny .env loader (KEY=VALUE lines); real env vars win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Long-tail token due-diligence agent (CoinGecko + Solana read-only)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fixture", action="store_true",
                      help="offline demo with labelled sample data (default without API key)")
    mode.add_argument("--live", action="store_true",
                      help="live CoinGecko data (needs COINGECKO_API_KEY)")
    parser.add_argument("--ids", default="",
                        help="comma-separated CoinGecko coin ids (live mode)")
    parser.add_argument("--wallet", default="",
                        help="Solana address for a read-only balance check "
                             "(or 'demo' in fixture mode)")
    parser.add_argument("--no-onchain", action="store_true",
                        help="skip the CoinGecko onchain trending-pools endpoint "
                             "(e.g. if your API tier does not include it); "
                             "the report will mark pool data unknown")
    parser.add_argument("--out", default="", help="write Markdown report to this path")
    parser.add_argument("--json", action="store_true", help="also print JSON summary")
    args = parser.parse_args(argv)

    load_dotenv()
    live = args.live or (not args.fixture and bool(os.environ.get("COINGECKO_API_KEY")))

    wallet = None
    notes: list[str] = []
    if live:
        try:
            client = CoinGeckoClient()
            if args.ids:
                tokens = client.markets([i.strip() for i in args.ids.split(",") if i.strip()])
            else:
                tokens = client.markets(client.trending_ids())
                if args.no_onchain:
                    notes.append(
                        "Onchain trending pools skipped (--no-onchain); "
                        "Solana pool liquidity and pool age are unknown "
                        "for this run.")
                else:
                    # Never fatal: on tier/rate-limit/network failure
                    # this returns [] and records a warning instead.
                    tokens += client.solana_trending_pools(limit=5)
            notes += client.warnings
        except CoinGeckoError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        mode_label = "LIVE (CoinGecko)"
        address = args.wallet or os.environ.get("SOLANA_WALLET_ADDRESS", "")
        if address and address != "demo":
            try:
                wallet = check_wallet(address)
            except SolanaError as exc:
                print(f"warning: wallet check failed: {exc}", file=sys.stderr)
    else:
        tokens = FIXTURE_TOKENS
        mode_label = "FIXTURE"
        if args.wallet:
            wallet = FIXTURE_WALLET

    for note in notes:
        print(f"warning: {note}", file=sys.stderr)
    report = render_report(tokens, wallet, mode_label, notes=notes)
    print(report)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report)
        print(f"[report written to {out}]", file=sys.stderr)
    if args.json:
        summary = [{
            "symbol": t.symbol, "source": t.source,
            "score": score_token(t).total, "grade": score_token(t).grade,
            "flags": score_token(t).flags,
        } for t in tokens]
        print(json.dumps({"mode": mode_label, "data_notes": notes,
                          "tokens": summary}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
