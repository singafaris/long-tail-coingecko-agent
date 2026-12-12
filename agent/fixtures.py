"""Fixture data for offline demo mode.

These numbers are ILLUSTRATIVE SAMPLES, not live market data. Every
report generated from them is labelled FIXTURE so nobody mistakes a
demo run for a real market read.
"""

from .scoring import TokenSnapshot

FIXTURE_TOKENS: list[TokenSnapshot] = [
    TokenSnapshot(
        symbol="SOL", name="Solana (fixture sample)",
        price_usd=172.40, market_cap_usd=89_000_000_000,
        volume_24h_usd=3_900_000_000, liquidity_usd=420_000_000,
        age_days=1700, price_change_24h_pct=2.8,
        top10_holder_pct=18.0, source="fixture",
    ),
    TokenSnapshot(
        symbol="MIDCAP", name="Mid-cap sample token (fixture)",
        price_usd=0.84, market_cap_usd=210_000_000,
        volume_24h_usd=18_000_000, liquidity_usd=300_000,
        age_days=180, price_change_24h_pct=-22.0,
        top10_holder_pct=52.0, source="fixture",
    ),
    TokenSnapshot(
        symbol="NEWCAT", name="Brand-new memecoin (fixture)",
        price_usd=0.00042, market_cap_usd=1_900_000,
        volume_24h_usd=2_600_000, liquidity_usd=38_000,
        age_days=3, price_change_24h_pct=64.0,
        top10_holder_pct=72.0, source="fixture",
    ),
]

FIXTURE_WALLET = {
    "address": "FIXTURE-WALLET (demo only, not a real address)",
    "sol_balance": 1.25,
    "token_accounts": [
        {"mint": "FIXTURE-MINT-USDC", "amount": 250.0, "decimals": 6},
        {"mint": "FIXTURE-MINT-OTHER", "amount": 12_000.0, "decimals": 9},
    ],
    "source": "fixture",
}
