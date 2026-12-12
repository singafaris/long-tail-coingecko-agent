# Superteam submission checklist — Long Tail: AI Agents with CoinGecko Data

Listing: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/

Deadlines (WIB, Asia/Jakarta):

- **Free CoinGecko API key claim: 13 Dec 2026, 06:59 WIB** ← do this first
- **Submission: 16 Dec 2026, 06:59 WIB**

Reward: 1st 3,000 / 2nd 2,000 / 3rd 1,250 USDC (Solana). 4th–5th get an
API plan only. Winning is competitive and not guaranteed; this checklist
only makes sure the submission is complete and on time.

## 1. Claim the API key (before 13 Dec 06:59 WIB)

- [ ] Open the listing above and follow its free-key claim flow using the
      work Gmail.
- [ ] Save the key somewhere private. Do **not** paste it into chat, code,
      screenshots, or the demo video.

## 2. Verify live mode once (same day the key arrives)

- [ ] `cp .env.example .env`, paste the key after `COINGECKO_API_KEY=`.
- [ ] Run the fixture demo and tests to confirm the local copy is healthy:
      `python3 -m unittest discover -s tests -v`
      `python3 -m agent.cli --fixture --wallet demo --out reports/sample-report.md`
- [ ] Run live once:
      `python3 -m agent.cli --live --wallet <your-solana-work-address> --out reports/live-report.md`
- [ ] Read the report's *Data completeness* section:
  - No warning → the onchain trending-pools endpoint is in your tier;
    demo it live as scripted.
  - Warning about onchain pools unavailable → the endpoint is not in your
    tier (or was rate-limited). The agent already fell back to trending +
    markets and marked pool liquidity/age unknown. Re-run once later to
    rule out a transient rate limit; if it persists, demo the fallback
    honestly using the fallback line in `DEMO_SCRIPT.md`, and optionally
    use `--no-onchain` so the run is clean and intentional.
- [ ] Confirm the wallet section shows your Solana work wallet read-only
      (balance + token accounts). No signing should ever be requested.

## 3. Publish the public repo

- [ ] Create a new **public** GitHub repo (suggested name:
      `long-tail-coingecko-agent`).
- [ ] Before pushing, verify no secrets are included:
      `.env` must not be committed (it is in `.gitignore`),
      `git status` shows no `.env`, and a quick search for your API key
      across the repo finds nothing.
- [ ] Push `agent/`, `tests/`, `reports/sample-report.md`, `README.md`,
      `DEMO_SCRIPT.md`, `SUBMISSION_CHECKLIST.md`, `.env.example`,
      `.gitignore`. Do not push `__pycache__/` or any live report that
      contains a wallet address you do not want public.
- [ ] Open the repo page logged-out and check the README renders, the
      sample table is visible in the first screen, and the quick-start
      command is copy-pasteable.

## 4. Record the demo video (max 3 minutes)

- [ ] Follow `DEMO_SCRIPT.md` (problem → fixture → live → Solana read-only).
- [ ] API key must never appear on screen: keep `.env` closed, terminal
      history clean, notifications off.
- [ ] If the onchain endpoint is unavailable on your tier, use the
      fallback line in the script and show the *Data completeness* warning
      on purpose — graceful degradation is a selling point.
- [ ] Upload the video (YouTube/Loom/etc.) and open the link logged-out to
      confirm it plays and is under 3:00.

## 5. Submit on Superteam Earn (before 16 Dec 06:59 WIB)

- [ ] Log in / create the Superteam Earn account with the work Gmail;
      complete the talent profile with your real name where asked.
- [ ] Connect the Solana work wallet as the payout wallet and double-check
      the address character by character before saving.
- [ ] Fill the submission form:
  - Project name: Long-Tail Token Due-Diligence Agent
  - One-liner: first-pass rug check for long-tail tokens on CoinGecko
    data, with transparent scoring and honest unknown-data flags.
  - Repo link (public), demo video link, and a short description naming
    the CoinGecko endpoints used and the Solana read-only integration.
  - State clearly what is live vs fixture, and mention the graceful
    fallback if the onchain endpoint is outside the key's tier.
- [ ] Submit, then screenshot/save the confirmation and re-open the
      submission to verify repo + video links work.

## 6. If you win

- [ ] Complete any KYC / payment form Superteam or the sponsor requests,
      with your real identity.
- [ ] Verify the payout transaction on-chain before considering it
      received; only then move funds from the work wallet to your main
      wallet.

## Never do

- Never commit or share the API key, seed phrase, or private key.
- Never present fixture data as live market data.
- Never sign a transaction or token approval to "verify" the wallet —
  this project is read-only by design.
