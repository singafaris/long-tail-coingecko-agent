# Long-Tail Token Due-Diligence Agent

**First-pass rug check for long-tail tokens, in seconds — with the receipts.**

Long-tail tokens are where people get rugged: thin liquidity, three-day-old
pools, top holders controlling most of the supply, volume larger than market
cap. This agent does the diligence first pass an agent (or a human) would
otherwise do by hand across trending lists and DEX pools, and shows its work:
every point of the 0–100 safety score is explained, and every missing data
field is flagged as **unknown** instead of being faked.

Built for the Superteam Earn **"Long Tail: AI Agents with CoinGecko Data"**
hackathon. **CoinGecko is the core data source** (discovery, market data, and
Solana DEX pool liquidity/age); **Solana integration is read-only** wallet
cross-checking via public JSON-RPC. Python 3.10+ standard library only — zero
dependencies, runs anywhere.

```bash
# Offline demo, no API key, clearly labelled sample data:
python3 -m agent.cli --fixture --wallet demo --out reports/sample-report.md

# Live: CoinGecko trending + trending Solana pools (key in .env):
python3 -m agent.cli --live --wallet <your-solana-address>
```

Sample output (fixture data, **not** live market data — full report in
[`reports/sample-report.md`](reports/sample-report.md)):

| Token | Liquidity | Age | 24h | Score | Grade |
|---|---|---|---|---|---|
| SOL (fixture) | $420.0M | 1,700d | +2.8% | 96.9 | A |
| MIDCAP (fixture) | $300.0K | 180d | −22.0% | 58.6 | C |
| NEWCAT (fixture) | $38.0K | 3d | +64.0% | 18.9 | E — thin liquidity, 3 days old, 72% top-10 control, volume > market cap |

> The score is a triage heuristic, not a prediction and not financial advice.
> Fixture/demo data is always labelled `FIXTURE` and is never live market data.

## Why judges / users should care

- **CoinGecko at the core, not bolted on.** Without CoinGecko there is no
  product: `/search/trending` decides what to diligence, `/coins/markets`
  supplies price/mcap/volume, and the onchain
  `/onchain/networks/solana/trending_pools` endpoint supplies the two numbers
  that actually matter for long-tail tokens — pool liquidity
  (`reserve_in_usd`) and pool age (`pool_created_at`).
- **Honest about missing data.** Holder concentration, DEX liquidity for
  listed coins, and pool data on API tiers that exclude the onchain endpoint
  are scored **neutral and flagged unknown** — never assumed safe, never
  invented. If the onchain endpoint is unavailable (tier, rate limit,
  outage), the agent degrades gracefully to trending + markets and says so
  in the report's *Data completeness* section instead of crashing.
- **Solana-native context.** A read-only wallet check (SOL balance + SPL
  holdings) sits next to the risk scores, answering "what do I already
  hold?" and "how risky is this token?" together. No signing, no transfers,
  no approvals, no private key anywhere.
- **Agent-consumable.** `--json` output lets another agent call this check
  before trading; an MCP wrapper is the obvious next step (see Roadmap).

## Architecture

```
CoinGecko API ──► agent/coingecko.py ──┐
  /search/trending                     │
  /coins/markets                       ├──► agent/scoring.py ──► agent/report.py
  /onchain/.../trending_pools          │    transparent 0-100    Markdown + JSON
     (graceful fallback if the         │    safety heuristic
      tier excludes it)                │
Solana JSON-RPC ─► agent/solana.py ────┘
  getBalance, getTokenAccountsByOwner (read-only)
```

```
agent/
  cli.py        argparse entry point, .env loading, fixture/live switch
  coingecko.py  CoinGecko live client + onchain fallback with warnings
  solana.py     Solana read-only JSON-RPC wallet check
  scoring.py    transparent safety-score heuristic + red flags
  fixtures.py   labelled offline sample data for demo mode
  report.py     Markdown due-diligence report renderer
tests/
  test_scoring.py    scoring components, flags, grades, fixture ranking
  test_fallback.py   onchain-unavailable fallback + unknown-field honesty
reports/
  sample-report.md   generated fixture demo output
DEMO_SCRIPT.md       3-minute demo video script
SUBMISSION_CHECKLIST.md  step-by-step Superteam submission checklist
```

## Quick start (no API key needed)

Requires Python 3.10+. No third-party dependencies.

```bash
cd long-tail-coingecko-agent
python3 -m agent.cli --fixture --wallet demo --out reports/sample-report.md
python3 -m unittest discover -s tests -v
```

That runs the full pipeline offline on labelled sample data: scoring, ranking,
red flags, verdicts, and a fixture wallet section.

## Live mode (CoinGecko API)

1. Claim the free hackathon API key from the
   [Superteam Earn listing](https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/)
   — the free-key claim deadline is **before** the submission deadline, check
   the listing page and `SUBMISSION_CHECKLIST.md`.
2. Copy `.env.example` to `.env` and paste your key after
   `COINGECKO_API_KEY=`. Never commit `.env` (it is gitignored); never show
   the key on screen in the demo video.
3. Run:

```bash
# Trending coins + trending Solana pools
python3 -m agent.cli --live

# Specific coins, plus a read-only Solana wallet check
python3 -m agent.cli --live --ids solana,bonk --wallet <your-solana-address>

# JSON summary for another agent / automation to consume
python3 -m agent.cli --live --json --out reports/live-report.md

# If your API tier does not include the onchain endpoint, skip it
# explicitly (the agent also falls back automatically — see below)
python3 -m agent.cli --live --no-onchain
```

## How CoinGecko is used (core of the product)

| Endpoint | What it feeds |
|---|---|
| `GET /search/trending` | Which tokens to diligence right now |
| `GET /coins/markets` | Price, market cap, 24h volume, 24h change |
| `GET /onchain/networks/solana/trending_pools` | Long-tail Solana pool liquidity (`reserve_in_usd`), pool age (`pool_created_at`), pool volume and price change |

The key is sent as the `x-cg-demo-api-key` header and is never logged.

### Graceful degradation (tier limits handled honestly)

The onchain trending-pools endpoint may not be included in every API key's
tier. If it is unavailable for any reason — tier exclusion, rate limit,
network error, empty response — the agent **does not crash and does not
invent pool numbers**. It continues with trending + markets data, prints a
warning, and embeds a *Data completeness* section in the report stating that
Solana pool liquidity/age are unknown for that run. Affected fields score
neutral points (liquidity 12/30, age 6/15) with explicit per-token flags.
The core endpoints (trending, markets) still fail loudly: without them there
is no live report worth writing. This behaviour is pinned by
`tests/test_fallback.py`.

Other known data limits, handled the same way:

- `/coins/markets` has no DEX liquidity and no launch date, so listed coins
  mark liquidity and age **unknown** (neutral + flag) unless pool data
  covers them.
- Holder concentration is not on the demo tier for most tokens, so live
  snapshots mark it **unknown** (neutral 8/20 + flag), never assumed safe.

## How Solana is integrated

Read-only JSON-RPC against a public endpoint (`SOLANA_RPC_URL`, default
`https://api.mainnet-beta.solana.com`):

- `getBalance` — SOL balance of the supplied address
- `getTokenAccountsByOwner` (SPL Token program, `jsonParsed`) — token holdings

No signing, no transfers, no approvals, no private key anywhere in the code.
The address is supplied at runtime (`--wallet` or `SOLANA_WALLET_ADDRESS`) and
is never hard-coded.

## Scoring formula (0-100 safety score)

| Component | Points | Rule |
|---|---|---|
| Liquidity | 30 | log10 scale, $10k pool → 0, $10M pool → 30, unknown → neutral 12 + flag |
| Volume / market cap | 20 | turnover sweet spot 0.02–0.50; too low = illiquid, >1 = churn/wash smell |
| Age | 15 | linear to 15 pts at 365 days, unknown → neutral 6 + flag |
| Volatility | 15 | 24h move 0% → 15, ≥50% → 0 |
| Holder concentration | 20 | top-10 holders 10% → 20, ≥80% → 0, unknown → neutral 8 + flag |

Grades: A ≥80, B ≥65, C ≥50, D ≥35, E <35. Hard red flags (thin liquidity,
<30 days old, ≥30% daily move, ≥50% top-10 control, volume > market cap, and
each unknown field) are listed per token regardless of total score.

## Demo

See `DEMO_SCRIPT.md` for the 3-minute demo video script. Short version:
problem (30s) → fixture run + report walkthrough (60s) → live CoinGecko run
with trending Solana pools (60s) → read-only wallet check + score explanation
(30s). If the onchain endpoint is not in the key's tier, the script includes
the fallback line: show the warning and the *Data completeness* section —
graceful degradation is a feature, not a failure to hide.

## Submitting

`SUBMISSION_CHECKLIST.md` is the step-by-step checklist: claim the API key
before its deadline, verify live mode once, publish the repo (no `.env`, no
secrets), record the demo, and submit on Superteam Earn before the deadline
with payout to your Solana wallet.

## Roadmap

- Holder concentration via CoinGecko onchain token endpoints / Solana RPC
  largest-accounts, replacing the current "unknown" flag.
- Watchlist mode: re-score on a schedule, alert on grade drops.
- MCP wrapper around the existing `--json` output so other agents can call
  the diligence check before trading.
