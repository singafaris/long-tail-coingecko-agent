"""Transparent token risk scoring.

The score is a *safety* score from 0 (very risky) to 100 (relatively
established). It is a heuristic for triage, NOT a prediction and NOT
financial advice. Every component is documented so a human can disagree
with the weights.

Components (100 points total)
-----------------------------
- Liquidity          30 pts  log10 scale: $10k pool -> ~0, $10M pool -> 30
- Volume / mcap      20 pts  daily turnover ratio; sweet spot 0.02-0.50.
                             Too low = illiquid, >1.0 = churn/wash-trade smell
- Age                15 pts  linear to 15 pts at 365 days, capped
- Volatility         15 pts  24h |price change|: 0% -> 15, >=50% -> 0
- Holder conc.       20 pts  top-10 holders %: 10% -> 20, >=80% -> 0.
                             Unknown concentration scores a neutral 8/20
                             and is flagged, never assumed safe.

Missing data is never scored as zero-risk or as worst-case: unknown
liquidity scores a neutral 12/30 and unknown age a neutral 6/15, each
with an explicit flag. This matters when an API tier does not include
the CoinGecko onchain pools endpoint (see coingecko.py fallback).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class TokenSnapshot:
    symbol: str
    name: str
    price_usd: float
    market_cap_usd: float
    volume_24h_usd: float
    liquidity_usd: float
    age_days: float
    price_change_24h_pct: float
    top10_holder_pct: float | None = None  # None = unknown
    source: str = "fixture"
    # False = the data source did not provide this field. The numeric
    # value is then a placeholder and must not be read as a real zero.
    liquidity_known: bool = True
    age_known: bool = True


@dataclass
class ScoreBreakdown:
    total: float
    grade: str
    components: dict[str, float] = field(default_factory=dict)
    flags: list[str] = field(default_factory=list)


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def liquidity_points(liquidity_usd: float) -> float:
    if liquidity_usd <= 0:
        return 0.0
    # log10: 1e4 -> 0, 1e7 -> 1
    return 30.0 * _clamp((math.log10(liquidity_usd) - 4) / 3)


def turnover_points(volume_24h_usd: float, market_cap_usd: float) -> float:
    if market_cap_usd <= 0 or volume_24h_usd <= 0:
        return 0.0
    ratio = volume_24h_usd / market_cap_usd
    if ratio < 0.02:
        return 20.0 * (ratio / 0.02) * 0.5  # illiquid: max 10
    if ratio <= 0.50:
        return 20.0
    if ratio >= 2.0:
        return 4.0  # extreme churn
    # decay 20 -> 4 between 0.50 and 2.0
    return 20.0 - 16.0 * ((ratio - 0.50) / 1.50)


def age_points(age_days: float) -> float:
    return 15.0 * _clamp(age_days / 365.0)


def volatility_points(price_change_24h_pct: float) -> float:
    return 15.0 * _clamp(1.0 - abs(price_change_24h_pct) / 50.0)


def concentration_points(top10_holder_pct: float | None) -> float:
    if top10_holder_pct is None:
        return 8.0  # neutral, flagged by caller
    return 20.0 * _clamp((80.0 - top10_holder_pct) / 70.0)


def grade_for(total: float) -> str:
    if total >= 80:
        return "A"
    if total >= 65:
        return "B"
    if total >= 50:
        return "C"
    if total >= 35:
        return "D"
    return "E"


def score_token(token: TokenSnapshot) -> ScoreBreakdown:
    components = {
        "liquidity": round(
            liquidity_points(token.liquidity_usd) if token.liquidity_known else 12.0, 2),
        "turnover": round(turnover_points(token.volume_24h_usd, token.market_cap_usd), 2),
        "age": round(age_points(token.age_days) if token.age_known else 6.0, 2),
        "volatility": round(volatility_points(token.price_change_24h_pct), 2),
        "concentration": round(concentration_points(token.top10_holder_pct), 2),
    }
    total = round(sum(components.values()), 2)

    flags: list[str] = []
    if not token.liquidity_known:
        flags.append("DEX liquidity unknown (not provided by this data source/tier): "
                     "scored neutral, verify pool depth manually.")
    elif token.liquidity_usd < 50_000:
        flags.append("Thin liquidity (<$50k): exits may move the price hard.")
    if not token.age_known:
        flags.append("Token/pool age unknown (not provided by this data source/tier): "
                     "scored neutral, verify launch date manually.")
    elif token.age_days < 30:
        flags.append("Very young token (<30 days): little track record.")
    if abs(token.price_change_24h_pct) >= 30:
        flags.append("Extreme 24h move (>=30%): volatility risk.")
    if token.top10_holder_pct is None:
        flags.append("Holder concentration unknown: scored neutral, verify manually.")
    elif token.top10_holder_pct >= 50:
        flags.append("Top-10 holders control >=50%: dump / rug risk.")
    if token.market_cap_usd > 0 and token.volume_24h_usd / token.market_cap_usd > 1.0:
        flags.append("Volume exceeds market cap: possible wash trading / churn.")
    if not flags:
        flags.append("No hard red flags from these five heuristics.")

    return ScoreBreakdown(total=total, grade=grade_for(total),
                          components=components, flags=flags)
