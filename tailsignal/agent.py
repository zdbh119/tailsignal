"""TailSignal agent core: score long-tail Solana pools, paper-trade, journal every decision."""
import json, math, os, time
from datetime import datetime, timezone

def f(v, default=0.0):
    try: return float(v)
    except (TypeError, ValueError): return default

def parse_pool(p):
    a = p.get("attributes", {})
    rel = p.get("relationships", {})
    mint = (rel.get("base_token", {}).get("data", {}).get("id", "") or "").replace("solana_", "")
    pc = a.get("price_change_percentage", {}) or {}
    tx = a.get("transactions", {}) or {}
    vol = a.get("volume_usd", {}) or {}
    created = a.get("pool_created_at")
    age_h = None
    if created:
        try:
            age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(created.replace("Z", "+00:00"))).total_seconds() / 3600
        except ValueError:
            pass
    return {
        "pool": a.get("address"), "name": a.get("name"), "mint": mint,
        "price": f(a.get("base_token_price_usd")), "fdv": f(a.get("fdv_usd")),
        "liquidity": f(a.get("reserve_in_usd")), "vol24": f(vol.get("h24")),
        "chg1h": f(pc.get("h1")), "chg6h": f(pc.get("h6")), "chg24h": f(pc.get("h24")),
        "buys24": (tx.get("h24") or {}).get("buys", 0), "sells24": (tx.get("h24") or {}).get("sells", 0),
        "age_h": age_h,
    }

def score(t):
    """Transparent 0-100 score. Returns (score, reasons, flags)."""
    s, reasons, flags = 0.0, [], []
    liq = t["liquidity"]
    if liq >= 500_000: s += 25; reasons.append(f"deep liquidity ${liq:,.0f}")
    elif liq >= 100_000: s += 18; reasons.append(f"healthy liquidity ${liq:,.0f}")
    elif liq >= 25_000: s += 10; reasons.append(f"thin liquidity ${liq:,.0f}")
    else: flags.append(f"very thin liquidity ${liq:,.0f}")
    ratio = t["vol24"] / liq if liq else 0
    if 0.3 <= ratio <= 3: s += 20; reasons.append(f"volume/liquidity {ratio:.2f} (active, not washed)")
    elif ratio > 3: s += 8; flags.append(f"volume/liquidity {ratio:.1f} (possible wash/churn)")
    elif ratio > 0.05: s += 10; reasons.append(f"volume/liquidity {ratio:.2f}")
    else: flags.append("near-zero turnover")
    if 2 <= t["chg6h"] <= 60: s += 20; reasons.append(f"6h momentum +{t['chg6h']:.1f}%")
    elif t["chg6h"] > 60: s += 8; flags.append(f"6h +{t['chg6h']:.0f}% (parabolic, late entry risk)")
    elif t["chg6h"] > -10: s += 8
    else: flags.append(f"6h {t['chg6h']:.1f}% (falling knife)")
    total_tx = t["buys24"] + t["sells24"]
    if total_tx:
        buy_share = t["buys24"] / total_tx
        if 0.5 <= buy_share <= 0.75: s += 15; reasons.append(f"buy share {buy_share:.0%} of {total_tx:,} txns")
        elif buy_share > 0.75: s += 6; flags.append(f"buy share {buy_share:.0%} (one-sided)")
        else: flags.append(f"buy share {buy_share:.0%} (sellers in control)")
    if t["age_h"] is not None:
        if t["age_h"] >= 72: s += 10; reasons.append(f"pool age {t['age_h']/24:.0f}d (survived)")
        elif t["age_h"] >= 24: s += 6
        else: flags.append(f"pool age {t['age_h']:.0f}h (brand new, rug window)")
    if 100_000 <= t["fdv"] <= 50_000_000: s += 10; reasons.append(f"FDV ${t['fdv']:,.0f} (long-tail zone)")
    elif t["fdv"] > 50_000_000: s += 4
    return round(min(s, 100), 1), reasons, flags

class PaperBook:
    """$10,000 virtual book. Every action journaled with evidence; nothing fabricated."""
    def __init__(self, path, cash=10_000.0):
        self.path = path
        if os.path.exists(path):
            d = json.load(open(path)); self.cash, self.positions, self.journal = d["cash"], d["positions"], d["journal"]
        else:
            self.cash, self.positions, self.journal = cash, {}, []
            self.log("init", f"Paper book opened with ${cash:,.0f} virtual cash. No real funds, no signing.")
    def save(self):
        json.dump({"cash": self.cash, "positions": self.positions, "journal": self.journal}, open(self.path, "w"), indent=1)
    def log(self, action, note, **kw):
        self.journal.append({"ts": datetime.now(timezone.utc).isoformat(), "action": action, "note": note, **kw})
    def equity(self, prices):
        return self.cash + sum(p["qty"] * prices.get(m, p["entry"]) for m, p in self.positions.items())
    def maybe_trade(self, ranked, max_pos=5, size=1_000.0, threshold=55):
        prices = {t["mint"]: t["price"] for t in ranked}
        exited = set()
        # exits first: take-profit +80%, stop -35%
        for mint, p in list(self.positions.items()):
            px = prices.get(mint)
            if not px: continue
            ret = px / p["entry"] - 1
            if ret >= 0.8 or ret <= -0.35:
                self.cash += p["qty"] * px
                self.log("sell", f"{p['name']} closed at {ret:+.1%} ({'take-profit' if ret>0 else 'stop-loss'})", mint=mint, price=px)
                del self.positions[mint]; exited.add(mint)
        # entries
        for t in ranked:
            if len(self.positions) >= max_pos or self.cash < size: break
            if t["score"] < threshold or t["mint"] in self.positions or t["mint"] in exited or not t["price"]: continue
            qty = size / t["price"]; self.cash -= size
            self.positions[t["mint"]] = {"name": t["name"], "qty": qty, "entry": t["price"], "score": t["score"]}
            self.log("buy", f"{t['name']} score {t['score']}: " + "; ".join(t["reasons"][:3]), mint=t["mint"], price=t["price"])
        self.save()
        return prices
