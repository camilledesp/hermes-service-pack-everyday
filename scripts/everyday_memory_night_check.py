#!/usr/bin/env python3
"""Everyday Service Pack: Memory night review, the "anything new?" check.

Prints the id of the newest message a person sent. Hermes compares it with
last night's output: unchanged means no new chats, so the review is skipped
and the AI never runs. Reads only.
"""
import os
import sqlite3
from pathlib import Path

HOME = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
SKIP_SOURCES = ("cron", "tool", "kanban", "subagent", "oneshot", "batch", "delegate")

try:
    db = sqlite3.connect(f"file:{HOME / 'state.db'}?mode=ro", uri=True, timeout=10)
    marks = ",".join("?" * len(SKIP_SOURCES))
    row = db.execute(
        "select max(m.id) from messages m join sessions s on s.id = m.session_id "
        f"where m.role = 'user' and coalesce(s.source, '') not in ({marks})",
        SKIP_SOURCES,
    ).fetchone()
    db.close()
    print(f"newest person message: {row[0] if row and row[0] else 'none'}")
except Exception:
    print("chat history not readable")
