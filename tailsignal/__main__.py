"""TailSignal CLI: scan | run | report | serve"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tailsignal.client import CoinGeckoClient
from tailsignal.agent import parse_pool, score, PaperBook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, "paper_book.json")
SNAP = os.path.join(ROOT, "last_scan.json")

def scan(client):
    seen, out, sources = set(), [], []
    for kind in ("trending_pools", "new_pools"):
        data, src = client.pools(kind)
        sources.append(f"{kind}: {src}")
        for p in data:
            t = parse_pool(p)
            if not t["mint"] or t["mint"] in seen or t["price"] <= 0: continue
            seen.add(t["mint"])
            t["score"], t["reasons"], t["flags"] = score(t)
            out.append(t)
    out.sort(key=lambda x: -x["score"])
    return out, sources

def main():
    ap = argparse.ArgumentParser(prog="tailsignal")
    ap.add_argument("cmd", choices=["scan", "run", "report", "serve"])
    ap.add_argument("--port", type=int, default=8787)
    a = ap.parse_args()
    client = CoinGeckoClient()
    if a.cmd in ("scan", "run"):
        ranked, sources = scan(client)
        json.dump({"sources": sources, "trail": client.trail, "pools": ranked}, open(SNAP, "w"), indent=1)
        print("Data by CoinGecko API | " + " | ".join(sources))
        print(f"{'SCORE':>5}  {'POOL':<28} {'PRICE':>12} {'LIQ $':>12} {'VOL24 $':>12} {'6H %':>7}")
        for t in ranked[:15]:
            print(f"{t['score']:>5}  {(t['name'] or '')[:28]:<28} {t['price']:>12.6g} {t['liquidity']:>12,.0f} {t['vol24']:>12,.0f} {t['chg6h']:>7.1f}")
            if t["flags"]: print(f"       ⚠ {'; '.join(t['flags'])}")
        if a.cmd == "run":
            book = PaperBook(BOOK)
            prices = book.maybe_trade(ranked)
            print(f"\nPaper book: cash ${book.cash:,.2f} | equity ${book.equity(prices):,.2f} | open positions {len(book.positions)}")
            for e in book.journal[-6:]: print(f"  [{e['action']}] {e['note']}")
    elif a.cmd == "report":
        book = PaperBook(BOOK)
        snap = json.load(open(SNAP)) if os.path.exists(SNAP) else {"pools": []}
        prices = {t["mint"]: t["price"] for t in snap["pools"]}
        print(f"Cash ${book.cash:,.2f} | Equity ${book.equity(prices):,.2f} | Positions {len(book.positions)}")
        for m, p in book.positions.items():
            px = prices.get(m, p["entry"]); print(f"  {p['name']}: entry {p['entry']:.6g} now {px:.6g} ({px/p['entry']-1:+.1%})")
        print("Journal:")
        for e in book.journal: print(f"  {e['ts'][:19]} [{e['action']}] {e['note']}")
    elif a.cmd == "serve":
        from tailsignal.dashboard import serve
        serve(a.port)

if __name__ == "__main__":
    main()
