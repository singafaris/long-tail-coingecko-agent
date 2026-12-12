import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.fixtures import FIXTURE_TOKENS
from agent.report import render_report
from agent.scoring import (
    TokenSnapshot, age_points, concentration_points, grade_for,
    liquidity_points, score_token, turnover_points, volatility_points,
)


def make_token(**overrides):
    base = dict(symbol="TST", name="Test", price_usd=1.0,
                market_cap_usd=100_000_000, volume_24h_usd=10_000_000,
                liquidity_usd=5_000_000, age_days=400,
                price_change_24h_pct=3.0, top10_holder_pct=25.0)
    base.update(overrides)
    return TokenSnapshot(**base)


class TestComponents(unittest.TestCase):
    def test_liquidity_log_scale(self):
        self.assertEqual(liquidity_points(0), 0)
        self.assertAlmostEqual(liquidity_points(10_000), 0, places=5)
        self.assertAlmostEqual(liquidity_points(10_000_000), 30, places=5)
        self.assertGreater(liquidity_points(1_000_000),
                           liquidity_points(100_000))

    def test_turnover_sweet_spot_and_churn(self):
        self.assertEqual(turnover_points(10_000_000, 100_000_000), 20)  # 0.10
        self.assertLess(turnover_points(100_000, 100_000_000), 10)       # illiquid
        self.assertLess(turnover_points(300_000_000, 100_000_000), 10)   # churn

    def test_age_and_volatility_caps(self):
        self.assertEqual(age_points(0), 0)
        self.assertEqual(age_points(365), 15)
        self.assertEqual(age_points(5000), 15)
        self.assertEqual(volatility_points(0), 15)
        self.assertEqual(volatility_points(-50), 0)
        self.assertEqual(volatility_points(80), 0)

    def test_concentration_unknown_is_neutral_not_safe(self):
        self.assertEqual(concentration_points(None), 8)
        self.assertGreater(concentration_points(10), concentration_points(70))
        self.assertEqual(concentration_points(90), 0)


class TestScore(unittest.TestCase):
    def test_established_scores_high_new_memecoin_scores_low(self):
        established = score_token(make_token())
        risky = score_token(make_token(
            market_cap_usd=1_000_000, volume_24h_usd=2_000_000,
            liquidity_usd=20_000, age_days=2, price_change_24h_pct=70,
            top10_holder_pct=75))
        self.assertGreater(established.total, 75)
        self.assertLess(risky.total, 35)
        self.assertIn(established.grade, "AB")
        self.assertIn(risky.grade, "DE")

    def test_flags_fire(self):
        score = score_token(make_token(liquidity_usd=10_000, age_days=5,
                                       top10_holder_pct=None))
        joined = " ".join(score.flags)
        self.assertIn("Thin liquidity", joined)
        self.assertIn("Very young", joined)
        self.assertIn("unknown", joined)

    def test_grade_boundaries(self):
        self.assertEqual(grade_for(80), "A")
        self.assertEqual(grade_for(65), "B")
        self.assertEqual(grade_for(50), "C")
        self.assertEqual(grade_for(35), "D")
        self.assertEqual(grade_for(34.9), "E")

    def test_fixture_ranking(self):
        scores = {t.symbol: score_token(t).total for t in FIXTURE_TOKENS}
        self.assertGreater(scores["SOL"], scores["MIDCAP"])
        self.assertGreater(scores["MIDCAP"], scores["NEWCAT"])


class TestReport(unittest.TestCase):
    def test_fixture_report_is_labelled(self):
        report = render_report(FIXTURE_TOKENS, None, "FIXTURE")
        self.assertIn("FIXTURE", report)
        self.assertIn("NOT live market data", report)
        self.assertIn("NEWCAT", report)
        self.assertIn("Not financial advice", report)


if __name__ == "__main__":
    unittest.main()
