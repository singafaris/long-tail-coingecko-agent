# Demo video script (max 3 minutes)

Record terminal + report side by side. Speak over it; keep it under 3:00.

## 0:00-0:30 — Problem
"Long-tail tokens are where people get rugged: thin liquidity, three-day-old
pools, top holders controlling the supply. Checking trending lists and DEX
pools by hand is slow. I built a due-diligence agent on the CoinGecko API that
does the first pass in seconds — and shows its work."

## 0:30-1:30 — Fixture demo (offline, labelled)
Run:
```bash
python3 -m agent.cli --fixture --wallet demo --out reports/sample-report.md
```
Walk the report table: established token scores high (grade A/B), mid-cap in
the middle, brand-new memecoin scores low (grade E) with flags — thin
liquidity, 3 days old, 72% top-10 control, volume bigger than market cap.
Point at the component breakdown: "Every point is explained. Liquidity 30,
turnover 20, age 15, volatility 15, concentration 20. It's a heuristic for
triage, not a prediction."

## 1:30-2:30 — Live CoinGecko
Run (API key already in .env, never show the key on screen):
```bash
python3 -m agent.cli --live --out reports/live-report.md
```
"This is live: CoinGecko trending coins plus trending Solana pools from the
onchain endpoint — that's where pool liquidity and pool age come from, the
data that actually matters for long-tail tokens. Where holder data isn't
available on the demo tier, the agent says unknown instead of faking it."

Fallback line, only if the onchain endpoint is not in your key's tier
(you will see a warning and a Data completeness section in the report —
show it on purpose, do not hide it):
"My key's tier doesn't include the onchain pools endpoint, so watch what
the agent does: it keeps running on trending and markets data, marks pool
liquidity and age unknown, scores them neutral, and flags them — no crash,
no invented numbers. That honesty is the product."

## 2:30-3:00 — Solana read-only + close
Run with your own address (or show the wallet section of the live report):
```bash
python3 -m agent.cli --live --wallet <your-solana-address>
```
"Solana integration is read-only JSON-RPC: SOL balance and SPL token holdings
next to the token risk scores. No signing, no transfers, no private key.
Next steps: holder concentration from onchain data, watchlist alerts on grade
drops, and an MCP wrapper so other agents can call this check before trading."
