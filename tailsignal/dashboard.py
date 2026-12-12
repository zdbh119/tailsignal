"""Zero-dependency dashboard: ranked pools, paper book, decision journal."""
import json, os
from http.server import BaseHTTPRequestHandler, HTTPServer
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def page():
    snap = json.load(open(os.path.join(ROOT, "last_scan.json"))) if os.path.exists(os.path.join(ROOT, "last_scan.json")) else {"pools": [], "sources": []}
    book = json.load(open(os.path.join(ROOT, "paper_book.json"))) if os.path.exists(os.path.join(ROOT, "paper_book.json")) else {"cash": 10000, "positions": {}, "journal": []}
    prices = {t["mint"]: t["price"] for t in snap["pools"]}
    equity = book["cash"] + sum(p["qty"] * prices.get(m, p["entry"]) for m, p in book["positions"].items())
    rows = "".join(
        f"<tr><td><b>{t['score']}</b></td><td>{t['name']}<br><small>{t['mint'][:16]}…</small></td>"
        f"<td>${t['liquidity']:,.0f}</td><td>${t['vol24']:,.0f}</td><td>{t['chg6h']:+.1f}%</td>"
        f"<td><small>{'; '.join(t['reasons'][:2])}</small><br><small class='warn'>{'⚠ ' + '; '.join(t['flags']) if t['flags'] else ''}</small></td></tr>"
        for t in snap["pools"][:15])
    journal = "".join(f"<li><b>[{e['action']}]</b> {e['note']}</li>" for e in reversed(book["journal"][-12:]))
    pos = "".join(f"<li>{p['name']} — entry {p['entry']:.6g}, now {prices.get(m, p['entry']):.6g} ({prices.get(m, p['entry'])/p['entry']-1:+.1%})</li>" for m, p in book["positions"].items()) or "<li>No open positions yet — run the agent.</li>"
    return f"""<!doctype html><meta charset=utf-8><title>TailSignal</title>
<style>body{{font-family:system-ui;background:#0b1020;color:#e8ecf8;max-width:1080px;margin:2rem auto;padding:0 1rem}}
table{{width:100%;border-collapse:collapse}}td,th{{padding:.45rem;border-bottom:1px solid #26304d;text-align:left}}
.warn{{color:#ffb86b}}small{{color:#9fb0d0}}.card{{background:#121a33;border-radius:14px;padding:1rem 1.2rem;margin:1rem 0}}</style>
<h1>📡 TailSignal — autonomous long-tail paper-trading agent</h1>
<p>Solana DEX pools scored from live onchain data. Paper money only: no signing, no real trades. <b>Data by CoinGecko API</b> · {' · '.join(snap['sources'])}</p>
<div class=card><h2>Paper book</h2><p>Equity <b>${equity:,.2f}</b> · Cash ${book['cash']:,.2f} · Positions {len(book['positions'])}</p><ul>{pos}</ul></div>
<div class=card><h2>Ranked long-tail pools</h2><table><tr><th>Score</th><th>Pool</th><th>Liquidity</th><th>Vol 24h</th><th>6h</th><th>Evidence</th></tr>{rows}</table></div>
<div class=card><h2>Decision journal (auditable)</h2><ul>{journal}</ul></div>"""

def serve(port=8787):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body = page().encode()
            self.send_response(200); self.send_header("content-type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a): pass
    print(f"TailSignal dashboard → http://localhost:{port}")
    HTTPServer(("127.0.0.1", port), H).serve_forever()
