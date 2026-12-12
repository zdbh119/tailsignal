import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tailsignal.agent import score, PaperBook

def tok(**kw):
    base = dict(pool="p", name="X / SOL", mint="m1", price=1.0, fdv=5_000_000, liquidity=200_000,
                vol24=200_000, chg1h=1, chg6h=10, chg24h=5, buys24=600, sells24=400, age_h=200)
    base.update(kw); return base

def test_healthy_scores_high():
    s, reasons, flags = score(tok()); assert s >= 80 and reasons

def test_thin_new_pool_flagged():
    s, _, flags = score(tok(liquidity=500, vol24=50, age_h=1, chg6h=300))
    assert s < 55 and any("thin" in f for f in flags)

def test_paper_book_roundtrip():
    with tempfile.TemporaryDirectory() as d:
        b = PaperBook(os.path.join(d, "b.json"))
        t = tok(); t["score"], t["reasons"], t["flags"] = score(t)
        b.maybe_trade([t]); assert len(b.positions) == 1 and b.cash == 9000
        t2 = dict(t, price=2.0)  # +100% triggers take-profit
        b.maybe_trade([t2]); assert len(b.positions) == 0 and b.cash == 11000
