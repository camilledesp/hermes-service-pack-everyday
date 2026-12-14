"""The pack installed in a throwaway Hermes home and loaded the way Hermes loads it: through Hermes's
own plugin discovery, hooks, skills, slash commands, `hermes everyday` and `hermes plugins validate`.

Each check runs in a separate Python process, as Hermes would, so nothing leaks between tests.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import textwrap
import unittest

from tests.support import PACK_ROOT, TempHomes, needs_hermes

PROBE = textwrap.dedent('''
    import json
    from hermes_cli.plugins import discover_plugins, get_plugin_command_handler, invoke_hook
    from hermes_cli.plugins import render_system_prompt_sections
    from tools.skills_tool import skill_view, skills_list
    discover_plugins()
    out = {}
    out["first"] = invoke_hook("pre_llm_call", platform="bluebubbles", user_message="hi", session_id="s",
                               is_first_turn=True, conversation_history=[], model="m")
    out["second"] = invoke_hook("pre_llm_call", platform="bluebubbles", user_message="hi", session_id="s",
                                is_first_turn=False, conversation_history=[], model="m")
    out["cron"] = invoke_hook("pre_llm_call", platform="cron", user_message="hi", session_id="r")
    out["sections"] = [(s.id, s.content[:40]) for s in render_system_prompt_sections({})]
    out["skills"] = [s["name"] for s in json.loads(skills_list()).get("skills", [])]
    out["onboarding"] = json.loads(skill_view("service-pack-everyday:everyday-onboarding")).get("content", "")
    out["night"] = json.loads(skill_view("service-pack-everyday:memory-night-review")).get("content", "")
    handler = get_plugin_command_handler("everyday")
    out["command"] = handler("") if handler else None
    print("PROBE" + json.dumps(out, default=str))
''')


@needs_hermes
class InstalledInHermes(TempHomes):
    def setUp(self):
        super().setUp()
        target = self.hermes_home / "plugins" / "service-pack-everyday"
        shutil.copytree(PACK_ROOT, target, ignore=shutil.ignore_patterns("__pycache__", ".git", "tests"))
        self.write_config("plugins:\n  enabled:\n    - service-pack-everyday\n")
        # HERMES_DISABLE_LAZY_INSTALLS: Hermes would otherwise fetch its default plugins and tools into
        # the throwaway home, in the background, outliving the test (hundreds of MB each run).
        self.env = dict(os.environ, HERMES_HOME=str(self.hermes_home), HOME=str(self.user_home),
                        HERMES_REAL_HOME=str(self.user_home), HERMES_DISABLE_LAZY_INSTALLS="1")

    def python(self, code: str) -> dict:
        done = subprocess.run([sys.executable, "-c", code], env=self.env, capture_output=True, text=True,
                              timeout=300, cwd=str(self.hermes_home))
        line = next((l for l in done.stdout.splitlines() if l.startswith("PROBE")), None)
        if line is None:
            raise AssertionError(f"probe failed:\n{done.stdout}\n{done.stderr}")
        return json.loads(line[len("PROBE"):])

    def hermes(self, *args: str) -> str:
        done = subprocess.run([sys.executable, "-m", "hermes_cli.main", *args], env=self.env, capture_output=True,
                              text=True, timeout=300, cwd=str(self.hermes_home))
        return done.stdout + done.stderr

    def test_loads_through_hermes_discovery(self):
        out = self.python(PROBE)
        first = " ".join(r.get("context", "") for r in out["first"] if isinstance(r, dict))
        second = " ".join(r.get("context", "") for r in out["second"] if isinstance(r, dict))
        self.assertIn("two or three that matter most", first)
        self.assertIn("hasn't done the Everyday setup", first)
        self.assertNotIn("hasn't done the Everyday setup", second)
        self.assertEqual([r for r in out["cron"] if r], [])
        self.assertIn(["service-pack-everyday", "# Everyday guidance\n\nBe someone the user"], out["sections"])
        self.assertIn("service-pack-everyday:everyday-onboarding", out["skills"])
        self.assertIn("service-pack-everyday:memory-night-review", out["skills"])
        self.assertIn("Everyday setup: getting to know the user", out["onboarding"])
        self.assertIn("Memory night review", out["night"])
        self.assertIn("/everyday setup yes", out["command"])

    def test_terminal_command(self):
        status = self.hermes("everyday", "status")
        self.assertIn("Everyday Service Pack", status)
        self.assertIn("Setup: not applied yet", status)
        self.assertIn("To go ahead: hermes everyday setup --yes", self.hermes("everyday", "setup"))
        self.assertIn("setup done", self.hermes("everyday", "setup", "--yes"))
        self.assertIn("made just now", self.hermes("everyday", "folder"))
        self.assertTrue((self.user_home / "Hermes" / "Start here.md").is_symlink())
        self.assertIn("setup undone", self.hermes("everyday", "undo", "--yes"))

    def test_the_routine_loads_the_night_review_skill(self):
        self.assertIn("setup done", self.hermes("everyday", "setup", "--yes"))
        out = self.python(textwrap.dedent('''
            import json
            from cron.jobs import list_jobs
            from cron.scheduler_prompt import _build_job_prompt
            (job,) = [j for j in list_jobs(include_disabled=True) if j["name"] == "Memory night review"]
            prompt = _build_job_prompt(job, prerun_script=(True, "No new chats since yesterday."))
            print("PROBE" + json.dumps({"prompt": prompt}))
        '''))
        self.assertIn('invoked the "service-pack-everyday:memory-night-review" skill', out["prompt"])
        self.assertIn("Like sleep after a day", out["prompt"])
        self.assertIn("No new chats since yesterday.", out["prompt"])

    def test_hermes_validator_passes(self):
        report = self.hermes("plugins", "validate", str(PACK_ROOT))
        self.assertIn("Validation passed", report)


if __name__ == "__main__":
    unittest.main()
