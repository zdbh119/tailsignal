# TailSignal — Autonomous Long-Tail Paper-Trading Agent

Built for **Long Tail: AI Agents with CoinGecko Data** (CoinGecko × Superteam Earn, Dec 2026).
**Data by CoinGecko API.**

The long tail of Solana tokens is where the opportunity *and* the rugs live. TailSignal is an
autonomous agent that scans live Solana DEX pools, scores them with a transparent rule engine,
paper-trades a $10,000 virtual book, and journals **every decision with its evidence** — so a
human (or another agent) can audit exactly why it acted. No real funds, no signing, no hype.

![Dashboard](screenshots/dashboard.png)

## What it does

1. **Scan** — pulls Solana `trending_pools` + `new_pools` from CoinGecko Onchain data.
2. **Score (0–100)** — liquidity depth, volume/liquidity health (wash-trading detector),
   6h momentum band, buy-share of transactions, pool age (rug window), FDV long-tail zone.
   Every point and every warning flag cites the underlying number.
3. **Act** — opens up to 5 paper positions ($1,000 each) in pools scoring ≥ 55;
   exits at +80% take-profit or −35% stop-loss on later runs.
4. **Journal** — append-only decision log with timestamps, prices, and reasons.
5. **Report** — CLI report + zero-dependency web dashboard (ranked pools, equity, journal).

## How CoinGecko API is used

- **Analyst / Pro tier** (`COINGECKO_API_KEY` set): `GET pro-api.coingecko.com/api/v3/onchain/networks/solana/{trending_pools,new_pools}`
  with `x-cg-pro-api-key`, plus token `info` lookups. This is the intended production path.
- **Keyless fallback** (no key): GeckoTerminal's public onchain API (CoinGecko's DEX data
  product), same response schema — so judges can run it end-to-end with zero setup.
- Every run records an endpoint audit trail (`last_scan.json`) and attributes
  "Data by CoinGecko API" in CLI and dashboard. API keys are read from the environment only
  and are never committed (see `.env.example`, `.gitignore`).

## How Solana is used

All market data is Solana onchain DEX data: pool reserves, volume, transaction buy/sell
counts, pool creation time, and base-token mint addresses across Solana DEXes. Positions are
tracked by mint; the roadmap adds wallet watchlists and Jupiter quote checks before any
real execution is even considered.

## Run it (Python 3.11+, standard library only)

```bash
python3 -m tailsignal scan     # ranked pools with evidence + risk flags
python3 -m tailsignal run      # scan + paper-trade + journal
python3 -m tailsignal report   # equity, positions, full decision journal
python3 -m tailsignal serve    # dashboard at http://localhost:8787
```

With an Analyst key: `COINGECKO_API_KEY=... python3 -m tailsignal run`
Tests: `python3 -m pytest tests -q` (or run the three test functions directly).

## Architecture

```
tailsignal/client.py     CoinGecko client: Pro/Demo/keyless tiers + endpoint audit trail
tailsignal/agent.py      pool parsing, transparent scoring, paper book + journal
tailsignal/__main__.py   CLI: scan / run / report / serve
tailsignal/dashboard.py  zero-dependency web dashboard
tests/test_agent.py      scoring + paper-book round-trip tests
```

## Safety & honesty

- Paper trading only. The agent never signs transactions or touches real funds.
- Scores are a research prompt, **not financial advice**; risk flags are shown next to
  every candidate, and missing data is never silently treated as zero-risk.
- Results shown anywhere come from live runs recorded in the journal — nothing fabricated.

## Roadmap

- Scheduled runs (cron) with equity-curve history and alert webhooks
- Holder-concentration checks via Analyst `top_holders`
- Wallet watchlist: "what would the agent do with *my* bag?"
- Optional LLM-written briefing on top of the deterministic journal
