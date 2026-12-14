"""The night review's two scripts, run the way Hermes runs them: as separate programs, against a
chat history written by Hermes's own session store."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import unittest

from tests.support import PACK_ROOT, TempHomes, needs_hermes

SCRIPTS = PACK_ROOT / "scripts"


def run(script: str, hermes_home) -> str:
    env = dict(os.environ, HERMES_HOME=str(hermes_home))
    done = subprocess.run([sys.executable, str(SCRIPTS / script)], env=env, capture_output=True,
                          text=True, timeout=60, cwd=str(hermes_home))
    if done.returncode:
        raise AssertionError(done.stderr)
    return done.stdout


@needs_hermes
class NightReviewScripts(TempHomes):
    def setUp(self):
        super().setUp()
        from persistence.conversation.messages import NewMessage
        from persistence.conversation.sessions import NewSession
        from persistence_assembly import open_persistence, profile_scope
        memories = self.hermes_home / "memories"
        memories.mkdir()
        (memories / "USER.md").write_text("About: test person")
        (memories / "MEMORY.md").write_text("Notes.")
        now = time.time()
        with open_persistence(profile_scope(home=self.hermes_home)) as store:
            def say(session, role, text, ago):
                store.messages.append(session, NewMessage.from_live(
                    {"role": role, "content": text, "timestamp": now - ago}))
            store.sessions.create(NewSession(session_id="chat-1", source="bluebubbles"))
            say("chat-1", "user", "We adopted a cat called Pixel last week.", 60)
            say("chat-1", "assistant", "Lovely! Searching cat food…", 50)
            say("chat-1", "assistant", "Congratulations on Pixel!", 40)
            store.sessions.create(NewSession(session_id="routine-1", source="cron"))
            say("routine-1", "user", "Nightly memory review.", 30)
        self.data = self.hermes_home / "plugin-data" / "service-pack-everyday"

    def test_check_prints_the_newest_person_message(self):
        out = run("everyday_memory_night_check.py", self.hermes_home)
        self.assertRegex(out, r"^newest person message: \d+$")

    def test_first_night_only_looks_forward(self):
        out = run("everyday_memory_night_gather.py", self.hermes_home)
        self.assertIn("No new chats since", out)
        state = json.loads((self.data / "memory-night-state.json").read_text())
        self.assertIsNotNone(state["pending"])

    def test_gathers_chats_people_wrote_and_backs_up_first(self):
        self.data.mkdir(parents=True)
        (self.data / "memory-night-state.json").write_text(json.dumps({"since": 0, "pending": None}))
        out = run("everyday_memory_night_gather.py", self.hermes_home)
        self.assertIn("New chats since", out)
        self.assertIn('=== Chat: "untitled"', out)
        self.assertIn("iMessage", out)
        self.assertIn("Person: We adopted a cat called Pixel last week.", out)
        self.assertIn("Hermes: Congratulations on Pixel!", out)
        self.assertNotIn("Searching cat food", out)  # only Hermes's last reply before the person speaks
        self.assertNotIn("Nightly memory review.", out)  # routines are not chats
        (backup,) = list((self.data / "memory-backups").iterdir())
        self.assertEqual((backup / "USER.md").read_text(), "About: test person")

    def test_moves_on_only_after_a_successful_review(self):
        self.data.mkdir(parents=True)
        pending = time.time() - 5
        (self.data / "memory-night-state.json").write_text(json.dumps({"since": 0, "pending": pending}))
        cron = self.hermes_home / "cron"
        cron.mkdir(exist_ok=True)
        job = {"name": "Memory night review", "last_status": "error",
               "last_run_at": "2099-01-01T00:00:00+00:00"}
        (cron / "jobs.json").write_text(json.dumps({"jobs": [job]}))
        self.assertIn("New chats since", run("everyday_memory_night_gather.py", self.hermes_home))
        state = json.loads((self.data / "memory-night-state.json").read_text())
        self.assertEqual(state["since"], 0)  # last review failed: the same chats are read again

        job["last_status"] = "ok"
        (cron / "jobs.json").write_text(json.dumps({"jobs": [job]}))
        run("everyday_memory_night_gather.py", self.hermes_home)
        state = json.loads((self.data / "memory-night-state.json").read_text())
        self.assertGreater(state["since"], 0)

    def test_keeps_the_last_30_backups(self):
        backups = self.data / "memory-backups"
        for day in range(35):
            (backups / f"2026-01-{day:02d}_000000").mkdir(parents=True)
        run("everyday_memory_night_gather.py", self.hermes_home)
        self.assertEqual(len(list(backups.iterdir())), 30)


if __name__ == "__main__":
    unittest.main()
