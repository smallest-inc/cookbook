#!/usr/bin/env python3
"""Your side of the integration: a tiny lead inbox that the voice agent writes to.

Routes:
  POST /tools/save-lead   called by the agent DURING the call (the save_lead tool). Appends to leads.csv,
                          and pings you on Telegram for hot leads (optional).
  POST /webhooks/atoms    called by Atoms AFTER the call (analytics-completed). Verifies the X-Signature
                          HMAC and appends the summary and metrics to calls.csv.
  GET  /                  a simple page listing leads and call summaries.

No dependencies beyond the Python standard library. Run:
  export WEBHOOK_SECRET=...            # from Dashboard > Webhooks (optional but recommended)
  export TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=...   # optional hot-lead alerts
  python server.py                     # listens on :8080
  ngrok http 8080                      # gives you the PUBLIC_URL for create_agent.py
"""
import csv
import hashlib
import hmac
import html
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
LEADS = HERE / "leads.csv"
CALLS = HERE / "calls.csv"
LEAD_COLS = ["received_at", "lead_name", "company", "phone", "products", "quantity", "buyer_type",
             "delivery_city", "timeline", "lead_temperature", "next_step", "callback_time", "email", "notes"]
CALL_COLS = ["received_at", "call_id", "summary", "metrics"]


def append(path, cols, row):
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerow(row)


def read(path):
    if not path.exists():
        return []
    with path.open() as f:
        return list(csv.DictReader(f))[::-1]


def telegram(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (token and chat):
        print("[alert]", text)
        return
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=5)
    except Exception as e:  # never fail the agent's tool call because an alert failed
        print("[alert failed]", e)


def signature_ok(raw, header):
    secret = os.environ.get("WEBHOOK_SECRET")
    if not secret:
        return True  # verification off; set WEBHOOK_SECRET in production
    expected = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, (header or "").strip())


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, body):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path.startswith("/tools/save-lead"):
            lead = json.loads(raw or b"{}")
            lead["received_at"] = datetime.now().isoformat(timespec="seconds")
            append(LEADS, LEAD_COLS, lead)
            if str(lead.get("lead_temperature", "")).lower() == "hot":
                telegram(f"Hot lead: {lead.get('company')} ({lead.get('lead_name')}), {lead.get('products')}, "
                         f"{lead.get('quantity')}, by {lead.get('timeline')}. Callback: {lead.get('callback_time')}. Phone {lead.get('phone')}")
            return self._json(200, {"status": "saved"})
        if self.path.startswith("/webhooks/atoms"):
            if not signature_ok(raw, self.headers.get("X-Signature")):
                return self._json(401, {"error": "bad signature"})
            event = json.loads(raw or b"{}")
            meta = event.get("metadata", event)
            analytics = meta.get("analytics") or {}
            metrics = {m.get("identifier"): m.get("value") for m in analytics.get("dispositionMetrics", [])}
            append(CALLS, CALL_COLS, {"received_at": datetime.now().isoformat(timespec="seconds"), "call_id": meta.get("callId"),
                                      "summary": analytics.get("summary", ""), "metrics": json.dumps(metrics)})
            return self._json(200, {"status": "ok"})
        self._json(404, {"error": "not found"})

    def do_GET(self):
        if self.path not in ("/", "/index.html"):
            return self._json(404, {"error": "not found"})
        rows = "".join(
            f"<tr><td>{html.escape(l['received_at'][11:16])}</td><td><b>{html.escape(l['company'])}</b><br>{html.escape(l['lead_name'])}</td>"
            f"<td>{html.escape(l['products'])}<br>{html.escape(l['quantity'])}</td><td>{html.escape(l['lead_temperature'])}</td>"
            f"<td>{html.escape(l['next_step'])}<br>{html.escape(l['callback_time'])}</td></tr>" for l in read(LEADS))
        calls = "".join(f"<li><code>{html.escape(c['call_id'] or '')}</code> {html.escape(c['summary'])}</li>" for c in read(CALLS))
        page = f"""<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=5><title>Lead inbox</title>
<style>body{{font-family:system-ui;margin:32px;color:#111}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #eee;padding:8px;text-align:left;vertical-align:top}}</style>
<h1>Lead inbox</h1><table><tr><th>Time</th><th>Lead</th><th>Need</th><th>Temp</th><th>Next step</th></tr>{rows or '<tr><td colspan=5>No leads yet.</td></tr>'}</table>
<h2>Call summaries</h2><ul>{calls or '<li>None yet.</li>'}</ul>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode())

    def log_message(self, fmt, *args):
        print(self.address_string(), fmt % args)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"Lead inbox on http://localhost:{port}")
    ThreadingHTTPServer(("", port), Handler).serve_forever()
