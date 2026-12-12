"""Human-readable due-diligence report rendering (Markdown + plain text)."""

from __future__ import annotations

from datetime import datetime, timezone

from .scoring import TokenSnapshot, score_token


def _money(value: float) -> str:
    if value >= 1_000_000_000:
        return f"${value / 1e9:,.2f}B"
    if value >= 1_000_000:
        return f"${value / 1e6:,.2f}M"
    if value >= 1_000:
        return f"${value / 1e3:,.1f}K"
    return f"${value:,.2f}"


def render_report(tokens: list[TokenSnapshot], wallet: dict | None,
                  mode: str, notes: list[str] | None = None) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Long-Tail Token Due-Diligence Report",
        "",
        f"- Generated: {now}",
        f"- Mode: **{mode}**"
        + (" — sample data, NOT live market data" if mode == "FIXTURE" else ""),
        "- Score: safety heuristic 0-100 (higher = more established). "
        "Not financial advice, not a prediction.",
    ]
    if notes:
        lines += ["", "## Data completeness", ""]
        lines += [f"- ⚠️ {note}" for note in notes]
        lines += ["", "Missing fields are scored neutral and flagged per "
                  "token below; they are never filled with invented numbers."]
    lines += [
        "",
        "| Token | Price | MCap | Vol 24h | Liquidity | Age | 24h | Score | Grade |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    scored = [(t, score_token(t)) for t in tokens]
    scored.sort(key=lambda pair: pair[1].total, reverse=True)
    for token, score in scored:
        lines.append(
            f"| {token.symbol} | ${token.price_usd:,.6g} | {_money(token.market_cap_usd)} "
            f"| {_money(token.volume_24h_usd)} "
            f"| {_money(token.liquidity_usd) if token.liquidity_known else 'unknown'} "
            f"| {f'{token.age_days:,.0f}d' if token.age_known else 'unknown'} "
            f"| {token.price_change_24h_pct:+.1f}% "
            f"| {score.total:.1f} | {score.grade} |"
        )

    for token, score in scored:
        lines += ["", f"## {token.symbol} — {token.name} "
                      f"(score {score.total:.1f}/100, grade {score.grade})", ""]
        lines.append("Components: " + ", ".join(
            f"{name} {pts:.1f}" for name, pts in score.components.items()))
        lines.append("")
        for flag in score.flags:
            lines.append(f"- {flag}")
        verdict = (
            "Relatively established by these heuristics; still verify contract + holders."
            if score.total >= 65 else
            "Mixed signals; manual verification required before any decision."
            if score.total >= 50 else
            "High-risk profile by these heuristics; treat as speculation only."
        )
        lines += ["", f"**Verdict:** {verdict}"]

    if wallet:
        lines += ["", "## Solana wallet (read-only check)", "",
                  f"- Address: `{wallet['address']}`",
                  f"- SOL balance: {wallet['sol_balance']:.6f} SOL",
                  f"- Source: {wallet['source']} (no signing, no transfers)"]
        for acct in wallet.get("token_accounts", []):
            lines.append(f"- Token `{acct['mint']}`: {acct['amount']:,.6g}")

    lines += ["", "---",
              "Data: CoinGecko API (live mode) / labelled fixtures (demo mode). "
              "Solana: public JSON-RPC read methods only."]
    return "\n".join(lines) + "\n"
