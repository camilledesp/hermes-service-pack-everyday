#!/usr/bin/env python3
"""Everyday Service Pack: Memory night review, step 1. Runs before Hermes's AI.

1. Saves a copy of Hermes's memory notes (MEMORY.md, USER.md) in the pack's data
   folder, plugin-data/service-pack-everyday/memory-backups/ (keeps the last 30).
2. Prints the chats since the last successful review, so the AI can tidy its
   memory. Chat history is only read, never changed.

Setup copies this file into Hermes's scripts folder, because Hermes only runs routine
scripts from there. Standard library only: it runs with whatever Python Hermes uses.
"""
import json
import os
import shutil
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

HOME = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
DATA = HOME / "plugin-data" / "service-pack-everyday"  # the pack's data folder (see paths.py)
STATE = DATA / "memory-night-state.json"
BACKUPS = DATA / "memory-backups"
JOB_NAME = "Memory night review"
# Sessions that no person typed in.
SKIP_SOURCES = {"cron", "tool", "kanban", "subagent", "oneshot", "batch", "delegate"}
KEEP_BACKUPS = 30
MAX_CHARS = 20000
USER_MAX, HERMES_MAX = 1500, 300
OK_STATUSES = {"ok", "delivery_queued", "delivery_failed"}
# How each chat's source is named in the review. Anything not listed shows its own name.
PLACES = {
    "local": "Hermes app", "gui": "Hermes app", "cli": "terminal", "tui": "terminal",
    "bluebubbles": "iMessage", "photon": "iMessage", "sms": "SMS", "whatsapp": "WhatsApp",
    "telegram": "Telegram", "signal": "Signal", "discord": "Discord", "slack": "Slack", "email": "email",
}


def load_state():
    try:
        return json.loads(STATE.read_text())
    except Exception:
        return {"since": time.time(), "pending": None}


def save_state(state):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state))
    os.replace(tmp, STATE)


def last_review_ok_after(t):
    """True when the job's last recorded run succeeded and started after the previous gather."""
    try:
        jobs = json.loads((HOME / "cron" / "jobs.json").read_text()).get("jobs", [])
    except Exception:
        return False
    for job in jobs:
        if job.get("name") != JOB_NAME:
            continue
        status, at = job.get("last_status"), job.get("last_run_at")
        if status in OK_STATUSES and at:
            try:
                return datetime.fromisoformat(at).timestamp() >= t - 900
            except Exception:
                return False
    return False


def backup():
    dest = BACKUPS / datetime.now().strftime("%Y-%m-%d_%H%M%S")
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("MEMORY.md", "USER.md"):
        src = HOME / "memories" / name
        if src.exists():
            shutil.copy2(src, dest / name)
    for old in sorted(p for p in BACKUPS.iterdir() if p.is_dir())[:-KEEP_BACKUPS]:
        shutil.rmtree(old, ignore_errors=True)
    return dest


def text_of(content):
    if not isinstance(content, str):
        return ""
    s = content.strip()
    if s.startswith("[{"):
        try:
            return " ".join(p.get("text", "") for p in json.loads(s) if isinstance(p, dict)).strip()
        except Exception:
            pass
    if s.startswith("[CONTEXT COMPACTION"):
        return ""
    return s


def clarify_answers(content):
    """Answers the person gave in Hermes's question forms."""
    try:
        data = json.loads(content)
    except Exception:
        return []
    out = []
    for r in data.get("responses", []) if isinstance(data, dict) else []:
        answer = r.get("user_response") if isinstance(r, dict) else None
        if answer:
            out.append(f'Person (answering "{clip(str(r.get("question", "")), 120)}"): {clip(str(answer), USER_MAX)}')
    return out


def clip(s, n):
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


def gather(since):
    db = sqlite3.connect(f"file:{HOME / 'state.db'}?mode=ro", uri=True, timeout=10)
    rows = db.execute(
        "select m.session_id, m.role, m.content, m.timestamp, s.source, coalesce(s.title, '') "
        "from messages m join sessions s on s.id = m.session_id "
        "where m.timestamp > ? and (m.role in ('user', 'assistant') "
        "or (m.role = 'tool' and m.tool_name = 'clarify')) order by m.timestamp",
        (since,),
    ).fetchall()
    db.close()
    chats, order = {}, []
    for sid, role, content, ts, source, title in rows:
        if (source or "") in SKIP_SOURCES:
            continue
        if role == "tool":
            lines = clarify_answers(content)
        else:
            text = text_of(content)
            lines = [("Person: " if role == "user" else "Hermes: ") + clip(text, USER_MAX if role == "user" else HERMES_MAX)] if text else []
        if not lines:
            continue
        if sid not in chats:
            chats[sid] = {"title": title, "source": source, "start": ts, "lines": []}
            order.append(sid)
        for line in lines:
            prev = chats[sid]["lines"]
            # Keep only Hermes's last message before the person speaks again (drop its step-by-step updates).
            if line.startswith("Hermes: ") and prev and prev[-1].startswith("Hermes: "):
                prev[-1] = line
            else:
                prev.append(line)
    blocks = []
    for sid in order:
        c = chats[sid]
        if not any(l.startswith("Person: ") for l in c["lines"]):
            continue
        when = datetime.fromtimestamp(c["start"]).strftime("%d %b %Y")
        place = PLACES.get(c["source"], c["source"])
        head = f'=== Chat: "{c["title"] or "untitled"}" ({when}, {place})'
        blocks.append(head + "\n" + "\n".join(c["lines"]))
    # Keep the newest chats when there is too much to read in one night.
    kept, total, left_out = [], 0, 0
    for b in reversed(blocks):
        if total + len(b) > MAX_CHARS and kept:
            left_out += 1
            continue
        kept.append(b)
        total += len(b)
    kept.reverse()
    return kept, left_out


def main():
    state = load_state()
    if state.get("pending") and last_review_ok_after(state["pending"]):
        state["since"] = state["pending"]
    now = time.time()
    try:
        where = backup()
        backup_line = f"A copy of your notes was saved before this review ({where.name})."
    except Exception as exc:
        print(f"The backup of your notes failed ({exc}). Do not change your memory tonight. Reply [SILENT].")
        return
    try:
        chats, left_out = gather(state["since"])
    except Exception as exc:
        print(f"Could not read the chat history ({exc}). Do not change your memory tonight. Reply [SILENT].")
        return
    state["pending"] = now
    save_state(state)
    since = datetime.fromtimestamp(state["since"]).strftime("%d %b %Y %H:%M")
    if not chats:
        print(f"No new chats since {since}. Change nothing and reply [SILENT].")
        return
    print(f"New chats since {since}: {len(chats)}. {backup_line}")
    print("The person's messages are shown in full; your replies are shortened.")
    if left_out:
        print(f"({left_out} older chats were left out to keep this short; they stay in past-chat search.)")
    print()
    print("\n\n".join(chats))


if __name__ == "__main__":
    sys.exit(main())
