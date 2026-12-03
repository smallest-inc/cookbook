#!/usr/bin/env python3
"""Create a knowledge base per agent and upload the PDFs in agents/<agent>/knowledge/.

Usage:
  export SMALLEST_API_KEY=sk_...
  python3 scripts/build_kb.py            # every agent that has a knowledge/ folder
  python3 scripts/build_kb.py 01         # agents whose folder starts with 01
  python3 scripts/build_kb.py 01 --replace   # delete the base's old items and upload again

Knowledge base IDs are stored in agents/kb.lock.json. build_agents.py fills ${KB_ID} in an
agent's tools from that file, so run this script before build_agents.py.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

BASE = "https://api.smallest.ai/atoms/v1"
ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "agents" / "kb.lock.json"


def api(method, path, body=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, method=method, data=data, headers={
        "Authorization": f"Bearer {os.environ['SMALLEST_API_KEY']}", "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read().decode()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} -> {e.code}: {e.read().decode()[:500]}")


def upload_pdf(kb_id, pdf):
    boundary = uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"media\"; filename=\"{pdf.name}\"\r\n"
            f"Content-Type: application/pdf\r\n\r\n").encode() + pdf.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    api("POST", f"/knowledgebase/{kb_id}/items/upload-media", raw=body,
        ctype=f"multipart/form-data; boundary={boundary}")


def main():
    prefixes = [a for a in sys.argv[1:] if not a.startswith("--")]
    replace = "--replace" in sys.argv
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    for folder in sorted((ROOT / "agents").iterdir()):
        pdfs = sorted((folder / "knowledge").glob("*.pdf")) if folder.is_dir() else []
        if not pdfs or (prefixes and not any(folder.name.startswith(p) for p in prefixes)):
            continue
        meta = json.loads((folder / "knowledge" / "kb.json").read_text())
        kb_id = lock.get(folder.name)
        if not kb_id:
            kb_id = api("POST", "/knowledgebase", {"name": meta["name"], "description": meta.get("description", "")})["data"]
            lock[folder.name] = kb_id
            LOCK.write_text(json.dumps(lock, indent=2) + "\n")
            print(f"{folder.name}: created knowledge base {kb_id}")
        items = api("GET", f"/knowledgebase/{kb_id}/items").get("data") or []
        if items and not replace:
            print(f"{folder.name}: {len(items)} item(s) already uploaded, skipping (pass --replace to re-upload)")
            continue
        for it in items:
            api("DELETE", f"/knowledgebase/{kb_id}/items/{it['_id']}")
        for pdf in pdfs:
            upload_pdf(kb_id, pdf)
            print(f"{folder.name}: uploaded {pdf.name}")
        for _ in range(30):  # wait until processing finishes
            items = api("GET", f"/knowledgebase/{kb_id}/items").get("data") or []
            states = [str(i.get("processingStatus") or i.get("status") or "") for i in items]
            if items and all(s.lower() in ("completed", "processed", "ready", "success", "") for s in states):
                break
            time.sleep(5)
        print(f"{folder.name}: items {[(i.get('title') or i.get('fileName') or i.get('name'), i.get('processingStatus') or i.get('status')) for i in items]}")


if __name__ == "__main__":
    main()
