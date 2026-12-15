"""Setup, undo and status, against Hermes's real settings writer and routine store."""
from __future__ import annotations

import json
import unittest

from tests.support import TempHomes, needs_hermes, submodule

FRESH_CONFIG = "model:\n  default: some-model\n"


def raw_config():
    from hermes_cli.config import read_raw_config_readonly
    return read_raw_config_readonly()


def jobs():
    from cron.jobs import list_jobs
    return list_jobs(include_disabled=True)


@needs_hermes
class Setup(TempHomes):
    def setUp(self):
        super().setUp()
        self.write_config(FRESH_CONFIG)
        self.setup = submodule("pack_setup")

    def test_preview_changes_nothing(self):
        before = (self.hermes_home / "config.yaml").read_text()
        text = self.setup.describe_plan(self.setup.make_plan(), "To go ahead: …")
        self.assertIn("This would change:", text)
        self.assertIn("Memory night review", text)
        self.assertEqual((self.hermes_home / "config.yaml").read_text(), before)
        self.assertEqual(jobs(), [])
        self.assertFalse((self.hermes_home / "scripts").exists())

    def test_setup_then_undo_puts_everything_back(self):
        before = raw_config()
        report = self.setup.apply_setup()
        self.assertIn("setup done", report)
        after = raw_config()
        self.assertIs(after["gateway"]["message_timestamps"]["enabled"], True)
        self.assertEqual(after["web"]["backend"], "firecrawl")
        self.assertEqual(after["memory"]["user_char_limit"], 2500)
        self.assertEqual(after["memory"]["memory_char_limit"], 1200)
        self.assertEqual(after["memory"]["nudge_interval"], 0)
        self.assertEqual(after["stt"]["language"], "")
        self.assertEqual(after["compression"]["idle_compact_after_seconds"], 3600)
        self.assertNotIn("session_search", after["tools"]["tool_search"]["defer"])
        self.assertEqual(after["model"], before["model"])  # nothing else touched

        (job,) = jobs()
        self.assertEqual(job["name"], "Memory night review")
        self.assertEqual(job["skills"], ["service-pack-everyday:memory-night-review"])
        self.assertEqual(job["enabled_toolsets"], ["memory"])
        self.assertEqual(job["deliver"], "inbox")
        for script in ("everyday_memory_night_gather.py", "everyday_memory_night_check.py"):
            self.assertTrue((self.hermes_home / "scripts" / script).exists())
        backups = list((self.hermes_home / "plugin-data" / "service-pack-everyday" / "settings-backups").iterdir())
        self.assertEqual(len(backups), 1)

        report = self.setup.apply_undo()
        self.assertIn("setup undone", report)
        self.assertEqual(raw_config(), before)
        self.assertEqual(jobs(), [])
        self.assertEqual(list((self.hermes_home / "scripts").iterdir()), [])
        self.assertIsNone(self.setup.load_record())

    def test_running_setup_twice_changes_nothing_the_second_time(self):
        self.setup.apply_setup()
        config, job_list = raw_config(), jobs()
        self.assertTrue(self.setup.make_plan().nothing_to_do)
        self.assertIn("already set up", self.setup.apply_setup())
        self.assertEqual(raw_config(), config)
        self.assertEqual(len(jobs()), len(job_list))
        text = self.setup.describe_plan(self.setup.make_plan(), "")
        self.assertIn("set by this pack's setup", text)

    def test_choices_the_person_made_are_left_alone(self):
        self.write_config(FRESH_CONFIG + "web:\n  backend: tavily\nstt:\n  language: fr\n"
                          "compression:\n  idle_compact_after_seconds: 600\nmemory:\n  user_char_limit: 4000\n")
        plan = self.setup.make_plan()
        changing = {setting.key for setting, _b, _n in plan.changes}
        self.assertNotIn("web.backend", changing)
        self.assertNotIn("stt.language", changing)
        self.assertNotIn("compression.idle_compact_after_seconds", changing)
        self.assertNotIn("memory.user_char_limit", changing)
        self.setup.apply_setup()
        config = raw_config()
        self.assertEqual(config["web"]["backend"], "tavily")
        self.assertEqual(config["stt"]["language"], "fr")
        self.assertEqual(config["compression"]["idle_compact_after_seconds"], 600)
        self.assertEqual(config["memory"]["user_char_limit"], 4000)

    def test_a_web_service_key_is_respected(self):
        # The key reaches the pack only through Hermes's profile-scoped secret lookup.
        from agent.secret_scope import reset_secret_scope, set_secret_scope
        token = set_secret_scope({"TAVILY_API_KEY": "not-a-real-key"})
        try:
            plan = self.setup.make_plan()
        finally:
            reset_secret_scope(token)
        self.assertNotIn("web.backend", {setting.key for setting, _b, _n in plan.changes})
        self.assertIn("TAVILY_API_KEY", "\n".join(why for _setting, why in plan.kept))

    def test_the_env_file_is_never_opened(self):
        # Credentials come through Hermes, never from files: the pack must not read .env itself,
        # even when a key sits there that Hermes hasn't loaded.
        import builtins
        import io
        import pathlib
        from unittest import mock
        (self.hermes_home / ".env").write_text("TAVILY_API_KEY=not-a-real-key\n")
        touched = []
        real_open, real_io_open = builtins.open, io.open
        real_path_open = pathlib.Path.open

        def watch(opener):
            def opened(file, *args, **kwargs):
                if pathlib.Path(str(file)).name == ".env":
                    touched.append(str(file))
                return opener(file, *args, **kwargs)
            return opened

        def watch_path(path, *args, **kwargs):
            if path.name == ".env":
                touched.append(str(path))
            return real_path_open(path, *args, **kwargs)

        with mock.patch.object(builtins, "open", watch(real_open)), \
                mock.patch.object(io, "open", watch(real_io_open)), \
                mock.patch.object(pathlib.Path, "open", watch_path):
            plan = self.setup.make_plan()
        self.assertEqual(touched, [])
        self.assertIn("web.backend", {setting.key for setting, _b, _n in plan.changes})

    def test_web_service_left_alone_when_hermes_cannot_say(self):
        # Several assistants served from one process and no profile scope active: Hermes refuses
        # to answer rather than guess, and the setup leaves the web service as it is.
        from unittest import mock
        import agent.secret_scope as secret_scope

        def refuse(name, default=None):
            raise secret_scope.UnscopedSecretError(name, "no profile scope")

        with mock.patch.object(secret_scope, "get_secret", refuse):
            plan = self.setup.make_plan()
        self.assertNotIn("web.backend", {setting.key for setting, _b, _n in plan.changes})
        self.assertIn("couldn't tell", "\n".join(why for _setting, why in plan.kept))

    def test_long_hermes_notes_keep_their_room(self):
        memories = self.hermes_home / "memories"
        memories.mkdir()
        (memories / "MEMORY.md").write_text("n" * 1500)
        plan = self.setup.make_plan()
        self.assertNotIn("memory.memory_char_limit", {setting.key for setting, _b, _n in plan.changes})

    def test_undo_leaves_settings_changed_after_setup(self):
        self.setup.apply_setup()
        from hermes_cli.config_backend import write_config_keys
        write_config_keys(self.hermes_home / "config.yaml", {"stt.language": "de"})
        report = self.setup.apply_undo()
        self.assertIn("Left as it is: Voice message language", report)
        self.assertEqual(raw_config()["stt"]["language"], "de")

    def test_an_existing_routine_is_updated_and_undo_restores_it(self):
        from tools.cronjob_tools import cronjob
        scripts = self.hermes_home / "scripts"
        scripts.mkdir()
        (scripts / "memory_night_gather.py").write_text("print('old')\n")
        (scripts / "memory_night_check.py").write_text("print('old')\n")
        skill = self.hermes_home / "skills" / "memory-night-review"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: memory-night-review\ndescription: old\n---\nOld.\n")
        created = json.loads(cronjob(action="create", name="Memory night review", schedule="17 3 * * *",
                                     prompt="Old prompt.", skills=["memory-night-review"],
                                     script="memory_night_gather.py", monitor_script="memory_night_check.py",
                                     enabled_toolsets=["memory"], deliver="inbox", failure_deliver="local",
                                     catch_up=False, timezone="Asia/Tokyo"))
        self.assertTrue(created["success"], created)
        old = jobs()[0]

        self.assertIn("Brought the \"Memory night review\" routine up to date", self.setup.apply_setup())
        (job,) = jobs()
        self.assertEqual(job["id"], old["id"])
        self.assertEqual(job["skills"], ["service-pack-everyday:memory-night-review"])
        self.assertEqual(job["script"], "everyday_memory_night_gather.py")
        self.assertEqual(job["timezone"], "Asia/Tokyo")  # untouched
        self.assertEqual(job["schedule_display"], "17 3 * * *")

        self.setup.apply_undo()
        (job,) = jobs()
        for key in ("prompt", "skills", "script", "monitor_script"):
            self.assertEqual(job[key], old[key], key)
        self.assertTrue((scripts / "memory_night_gather.py").exists())  # the old scripts stay

    def test_records_from_the_earlier_version_are_carried_over(self):
        legacy = self.hermes_home / "service-pack"
        (legacy / "memory-backups" / "2026-12-13_140211").mkdir(parents=True)
        (legacy / "memory-backups" / "2026-12-13_140211" / "USER.md").write_text("old profile")
        (legacy / "memory-night-state.json").write_text('{"since": 1797170000.0, "pending": null}')
        (legacy / "onboarding-state.json").write_text('{"offered_at": "2026-12-13T21:54:00+00:00"}\n')
        report = self.setup.apply_setup()
        self.assertIn("Carried over from the earlier version", report)
        data = self.hermes_home / "plugin-data" / "service-pack-everyday"
        self.assertEqual((data / "memory-backups" / "2026-12-13_140211" / "USER.md").read_text(), "old profile")
        self.assertIn("1797170000", (data / "memory-night-state.json").read_text())
        self.assertTrue((data / "onboarding.json").exists())
        self.assertTrue((legacy / "memory-night-state.json").exists())  # copied, not moved

    def test_status_never_fails(self):
        text = self.setup.status()
        self.assertIn("Setup: not applied yet", text)
        self.setup.apply_setup()
        text = self.setup.status()
        self.assertIn("Settings: as the pack recommends", text)
        self.assertIn("Night review: set up", text)

    def test_outdated_scripts_are_refreshed(self):
        self.setup.apply_setup()
        (self.hermes_home / "scripts" / "everyday_memory_night_check.py").write_text("print('old version')\n")
        self.assertIn("needs updating", self.setup.status())
        self.assertIn("scripts are brought up to date", self.setup.describe_plan(self.setup.make_plan(), ""))
        self.setup.apply_setup()
        self.assertEqual(self.setup.outdated_scripts(), [])


@needs_hermes
class Commands(TempHomes):
    def test_slash_command_words(self):
        self.write_config(FRESH_CONFIG)
        commands = submodule("commands")
        self.assertIn("/everyday setup yes", commands.slash_command(""))
        self.assertIn("Unknown action", commands.slash_command("frobnicate"))
        self.assertIn("To go ahead: /everyday setup yes", commands.slash_command("setup"))
        self.assertEqual(jobs(), [])
        self.assertIn("setup done", commands.slash_command("setup yes"))
        self.assertIn("This would put back", commands.slash_command("undo"))
        self.assertIn("setup undone", commands.slash_command("undo yes"))
        self.assertIn("nothing to undo", commands.slash_command("undo yes"))


if __name__ == "__main__":
    unittest.main()
