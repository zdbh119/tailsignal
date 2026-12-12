# TailSignal — 3-minute demo script

**0:00–0:25 Hook.** "Solana's long tail: thousands of new pools a day, most die, a few run.
Nobody can watch them all. TailSignal is an agent that does — and shows its work."
Show dashboard header + "Data by CoinGecko API".

**0:25–1:10 Live scan.** Run `python3 -m tailsignal scan` on camera. Point at top pool:
score, liquidity, volume/liquidity, 6h momentum. Point at a flagged pool: wash-volume /
brand-new rug-window warning. "Every number is live CoinGecko onchain data; every flag
explains itself."

**1:10–1:55 Agent acts.** Run `python3 -m tailsignal run`. Show paper buys with reasons,
cash/equity line. "It sizes positions, caps at five, exits at +80/−35 — paper money,
zero signing, fully autonomous between runs."

**1:55–2:35 Audit trail.** `python3 -m tailsignal report` + dashboard journal.
"Every decision is journaled with evidence and timestamp. A judge — or another agent —
can replay why it acted. No fabricated results, ever."

**2:35–3:00 Close.** Analyst key path (env var, never committed), roadmap:
scheduled runs, holder checks, wallet watchlist. "TailSignal: the long tail, watched
by an agent that keeps receipts."

Recording checklist: fresh `paper_book.json` deleted before take 1 (clean $10k start);
terminal font ≥16; dashboard at localhost:8787 in second tab; end card with repo URL + X @John1109535051.
