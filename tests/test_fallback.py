"""Fallback behaviour when the CoinGecko onchain endpoint is unavailable.

The trending-pools endpoint may not be included in a given API key's
tier. These tests pin the contract: the run continues on trending +
markets data, the gap is surfaced as a warning, and missing liquidity /
age are scored neutral and flagged — never invented, never read as a
real zero.
"""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.coingecko import CoinGeckoClient, CoinGeckoError
from agent.report import render_report
from agent.scoring import TokenSnapshot, score_token


def make_client():
    with patch.dict("os.environ", {"COINGECKO_API_KEY": "test-key-not-real"}):
        return CoinGeckoClient()


MARKETS_ROW = {
    "symbol": "bonk", "name": "Bonk", "current_price": 0.00002,
    "market_cap": 1_500_000_000, "total_volume": 80_000_000,
    "price_change_percentage_24h": 4.5,
}


class TestOnchainFallback(unittest.TestCase):
    def test_tier_error_returns_empty_and_warns_not_raises(self):
        client = make_client()

        def fake_get(path, params=None):
            raise CoinGeckoError(
                "CoinGecko HTTP 403 on /onchain/networks/solana/trending_pools",
                status_code=403)

        with patch.object(client, "_get", side_effect=fake_get):
            pools = client.solana_trending_pools(limit=5)
        self.assertEqual(pools, [])
        self.assertEqual(len(client.warnings), 1)
        self.assertIn("HTTP 403", client.warnings[0])
        self.assertIn("unknown", client.warnings[0])

    def test_network_error_also_falls_back(self):
        client = make_client()
        with patch.object(client, "_get",
                          side_effect=CoinGeckoError("request failed")):
            self.assertEqual(client.solana_trending_pools(), [])
        self.assertIn("request failed", client.warnings[0])

    def test_empty_pool_response_warns(self):
        client = make_client()
        with patch.object(client, "_get", return_value={"data": []}):
            self.assertEqual(client.solana_trending_pools(), [])
        self.assertIn("no pools", client.warnings[0])

    def test_markets_still_works_when_onchain_is_down(self):
        """The whole point: core data survives an onchain outage."""
        client = make_client()

        def fake_get(path, params=None):
            if path.startswith("/onchain/"):
                raise CoinGeckoError("CoinGecko HTTP 401", status_code=401)
            return [MARKETS_ROW]

        with patch.object(client, "_get", side_effect=fake_get):
            tokens = client.markets(["bonk"])
            tokens += client.solana_trending_pools(limit=5)
        self.assertEqual([t.symbol for t in tokens], ["BONK"])
        self.assertEqual(len(client.warnings), 1)

    def test_core_endpoint_failure_still_raises(self):
        """Without trending/markets there is no report worth writing."""
        client = make_client()
        with patch.object(client, "_get",
                          side_effect=CoinGeckoError("HTTP 500", status_code=500)):
            with self.assertRaises(CoinGeckoError):
                client.markets(["bonk"])


class TestUnknownFieldsScoredHonestly(unittest.TestCase):
    def test_markets_snapshot_marks_liquidity_and_age_unknown(self):
        client = make_client()
        with patch.object(client, "_get", return_value=[MARKETS_ROW]):
            (token,) = client.markets(["bonk"])
        self.assertFalse(token.liquidity_known)
        self.assertFalse(token.age_known)
        score = score_token(token)
        # Neutral points, not 0 (worst case) and not full marks.
        self.assertEqual(score.components["liquidity"], 12.0)
        self.assertEqual(score.components["age"], 6.0)
        joined = " ".join(score.flags)
        self.assertIn("liquidity unknown", joined)
        self.assertIn("age unknown", joined)
        self.assertNotIn("Thin liquidity", joined)
        self.assertNotIn("Very young", joined)

    def test_known_zero_liquidity_still_scores_zero(self):
        token = TokenSnapshot(
            symbol="TST", name="Test", price_usd=1.0,
            market_cap_usd=10_000_000, volume_24h_usd=1_000_000,
            liquidity_usd=0.0, age_days=400, price_change_24h_pct=1.0,
            top10_holder_pct=20.0)
        score = score_token(token)
        self.assertEqual(score.components["liquidity"], 0.0)
        self.assertIn("Thin liquidity", " ".join(score.flags))

    def test_report_shows_unknown_and_completeness_notes(self):
        token = TokenSnapshot(
            symbol="BONK", name="Bonk", price_usd=0.00002,
            market_cap_usd=1_500_000_000, volume_24h_usd=80_000_000,
            liquidity_usd=0.0, liquidity_known=False,
            age_days=0.0, age_known=False, price_change_24h_pct=4.5,
            source="coingecko-live")
        note = ("CoinGecko onchain trending pools unavailable (HTTP 403); "
                "pool liquidity and age are unknown for this run.")
        report = render_report([token], None, "LIVE (CoinGecko)", notes=[note])
        self.assertIn("## Data completeness", report)
        self.assertIn("HTTP 403", report)
        self.assertIn("| unknown | unknown |", report)
        self.assertIn("never filled with invented numbers", report)


if __name__ == "__main__":
    unittest.main()
