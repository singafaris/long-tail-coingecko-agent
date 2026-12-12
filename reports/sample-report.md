# Long-Tail Token Due-Diligence Report

- Generated: 2026-12-11 16:24 UTC
- Mode: **FIXTURE** — sample data, NOT live market data
- Score: safety heuristic 0-100 (higher = more established). Not financial advice, not a prediction.

| Token | Price | MCap | Vol 24h | Liquidity | Age | 24h | Score | Grade |
|---|---|---|---|---|---|---|---|---|
| SOL | $172.4 | $89.00B | $3.90B | $420.00M | 1,700d | +2.8% | 96.9 | A |
| MIDCAP | $0.84 | $210.00M | $18.00M | $300.0K | 180d | -22.0% | 58.6 | C |
| NEWCAT | $0.00042 | $1.90M | $2.60M | $38.0K | 3d | +64.0% | 18.9 | E |

## SOL — Solana (fixture sample) (score 96.9/100, grade A)

Components: liquidity 30.0, turnover 20.0, age 15.0, volatility 14.2, concentration 17.7

- No hard red flags from these five heuristics.

**Verdict:** Relatively established by these heuristics; still verify contract + holders.

## MIDCAP — Mid-cap sample token (fixture) (score 58.6/100, grade C)

Components: liquidity 14.8, turnover 20.0, age 7.4, volatility 8.4, concentration 8.0

- Top-10 holders control >=50%: dump / rug risk.

**Verdict:** Mixed signals; manual verification required before any decision.

## NEWCAT — Brand-new memecoin (fixture) (score 18.9/100, grade E)

Components: liquidity 5.8, turnover 10.7, age 0.1, volatility 0.0, concentration 2.3

- Thin liquidity (<$50k): exits may move the price hard.
- Very young token (<30 days): little track record.
- Extreme 24h move (>=30%): volatility risk.
- Top-10 holders control >=50%: dump / rug risk.
- Volume exceeds market cap: possible wash trading / churn.

**Verdict:** High-risk profile by these heuristics; treat as speculation only.

## Solana wallet (read-only check)

- Address: `FIXTURE-WALLET (demo only, not a real address)`
- SOL balance: 1.250000 SOL
- Source: fixture (no signing, no transfers)
- Token `FIXTURE-MINT-USDC`: 250
- Token `FIXTURE-MINT-OTHER`: 12,000

---
Data: CoinGecko API (live mode) / labelled fixtures (demo mode). Solana: public JSON-RPC read methods only.
