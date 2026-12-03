#!/usr/bin/env python3
"""Create or update the workshop agents on Atoms from agents/<folder>/{config.json,prompt.md}.

Usage:
  export SMALLEST_API_KEY=sk_...
  export LEAD_WEBHOOK_URL=https://...        # optional, enables the log_lead tool
  python3 scripts/build_agents.py            # build all agents
  python3 scripts/build_agents.py 01         # build agents whose folder starts with 01

Agent IDs are stored in agents/agents.lock.json so re-runs update the same agents.
Flow per agent: POST /agent (first run only) -> find default branch ->
PUT /agent/{id}/branches/{branch}/draft -> POST .../draft/publish.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE = os.environ.get("ATOMS_BASE_URL", "https://api.smallest.ai/atoms/v1")
ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT / "agents"
LOCK = AGENTS_DIR / "agents.lock.json"


def api(method, path, body=None):
    key = os.environ.get("SMALLEST_API_KEY")
    if not key:
        sys.exit("Set SMALLEST_API_KEY first.")
    req = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            text = r.read().decode()
            return json.loads(text) if text else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode()
        raise SystemExit(f"{method} {path} -> {e.code}: {detail[:1500]}")


def integration_tool_ids():
    """Map integration tool name (e.g. gmail_send_email) -> toolId for this org."""
    data = api("GET", "/tool").get("data") or []
    if isinstance(data, dict):
        data = data.get("tools", [])
    out = {}
    for t in data:
        name = (t.get("definition") or {}).get("name")
        if name:
            out[name] = t.get("toolId")
    return out


def resolve_env(obj):
    """Replace ${VAR} in strings with environment values."""
    if isinstance(obj, str):
        return re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), m.group(0)), obj)
    if isinstance(obj, list):
        return [resolve_env(x) for x in obj]
    if isinstance(obj, dict):
        return {k: resolve_env(v) for k, v in obj.items()}
    return obj


def default_branch(agent_id):
    data = api("GET", f"/agent/{agent_id}/branches")["data"]
    for item in data.get("branches", []):
        b = item.get("branch", item)
        if b.get("isDefault"):
            return b["_id"]
    raise SystemExit(f"No default branch found for {agent_id}: {json.dumps(data)[:500]}")


def build(folder, lock, tool_ids):
    cfg = json.loads((folder / "config.json").read_text())
    prompt = (folder / "prompt.md").read_text()
    key = folder.name

    agent_id = lock.get(key)
    if not agent_id:
        res = api("POST", "/agent", {"name": cfg["name"], "description": cfg.get("description", ""), **cfg.get("create", {})})
        agent_id = res["data"] if isinstance(res["data"], str) else res["data"].get("_id")
        lock[key] = agent_id
        LOCK.write_text(json.dumps(lock, indent=2) + "\n")
        print(f"  created {agent_id}")

    tools = []
    # ${KB_ID} is this agent's knowledge base from agents/kb.lock.json (created by scripts/build_kb.py)
    kb_lock = ROOT / "agents" / "kb.lock.json"
    kb_id = json.loads(kb_lock.read_text()).get(folder.name) if kb_lock.exists() else None
    raw_tools = json.loads(json.dumps(cfg.get("tools", [])).replace("${KB_ID}", kb_id or "${KB_ID}"))
    for t in resolve_env(raw_tools):
        if "${" in json.dumps(t):
            print(f"  skip tool {t['name']}: unresolved env var (set it to enable)")
            continue
        tools.append(t)

    refs, missing = [], []
    for name in cfg.get("toolRefsByName", []):
        (refs if name in tool_ids else missing).append(tool_ids.get(name, name))
    if missing:
        print(f"  integration tools not connected yet, skipped: {missing}")

    draft = dict(cfg["draft"])
    # Integration tools (Gmail, Calendar) are library tools referenced by id. toolRefs must sit
    # inside singlePromptConfig; at the top level of the draft the API drops it silently.
    draft["singlePromptConfig"] = {"prompt": prompt, "tools": tools, "toolRefs": refs}
    draft["postCallAnalyticsConfig"] = cfg["postCallAnalyticsConfig"]

    branch = default_branch(agent_id)
    api("PUT", f"/agent/{agent_id}/branches/{branch}/draft", draft)
    pub = api("POST", f"/agent/{agent_id}/branches/{branch}/draft/publish", {"label": "build_agents.py"})
    state = (pub.get("data") or {}).get("state", "?")
    print(f"  published ({state}) https://app.smallest.ai/dashboard/agents/{agent_id}")
    return agent_id


def main():
    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    tool_ids = integration_tool_ids()
    for folder in sorted(p for p in AGENTS_DIR.iterdir() if p.is_dir() and (p / "config.json").exists()):
        if prefix and not folder.name.startswith(prefix):
            continue
        print(folder.name)
        build(folder, lock, tool_ids)


if __name__ == "__main__":
    main()
