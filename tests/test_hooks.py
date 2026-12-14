"""The notes next to messages and step results, and the repeat stop."""
from __future__ import annotations

import json
import unittest

from tests.support import TempHomes, submodule

VOICE = '"what time is the pharmacy open tomorrow"\n[User sent audio: /tmp/audio_cache/clip_01.ogg]'


class MessageNotes(TempHomes):
    def notes(self, **kwargs):
        hooks = submodule("hooks")
        base = {"platform": "bluebubbles", "user_message": "hello", "session_id": "s1"}
        base.update(kwargs)
        result = hooks.notes_for_message(**base)
        return result["context"] if result else ""

    def test_ask_first_note_on_every_message(self):
        first, second = self.notes(), self.notes()
        self.assertIn("Service pack note", first)
        self.assertIn("two or three that matter most", second)

    def test_setup_offered_once_then_recorded(self):
        self.assertIn("hasn't done the Everyday setup", self.notes())
        self.assertNotIn("hasn't done the Everyday setup", self.notes())
        record = self.hermes_home / "plugin-data" / "service-pack-everyday" / "onboarding.json"
        self.assertIn("offered_at", json.loads(record.read_text()))
        record.unlink()  # deleting the record offers it again
        self.assertIn("hasn't done the Everyday setup", self.notes())

    def test_setup_offer_from_earlier_version_counts(self):
        legacy = self.hermes_home / "service-pack"
        legacy.mkdir()
        (legacy / "onboarding-state.json").write_text('{"offered_at": "2026-12-13T21:54:00+00:00"}\n')
        self.assertNotIn("hasn't done the Everyday setup", self.notes())
        record = self.hermes_home / "plugin-data" / "service-pack-everyday" / "onboarding.json"
        self.assertTrue(record.exists())

    def test_nothing_for_routines_or_helper_agents(self):
        self.assertEqual(self.notes(platform="cron"), "")
        self.assertEqual(self.notes(platform=""), "")
        self.assertEqual(self.notes(parent_session_id="parent"), "")
        # ...and the one-time offer is still there for the first real chat
        self.assertIn("hasn't done the Everyday setup", self.notes())

    def test_voice_note_only_for_transcribed_voice_messages(self):
        self.notes()  # use up the one-time offer
        self.assertIn("this was a voice message", self.notes(user_message=VOICE))
        self.assertNotIn("this was a voice message", self.notes(user_message="a typed message"))
        parts = [{"type": "text", "text": VOICE}]
        self.assertIn("this was a voice message", self.notes(user_message=parts))

    def test_edited_texts_are_used(self):
        texts = submodule("paths").TEXTS
        original = (texts / "ask-first.md").read_text(encoding="utf-8")
        try:
            (texts / "ask-first.md").write_text("Custom note.", encoding="utf-8")
            self.assertIn("[Custom note.]", self.notes())
        finally:
            (texts / "ask-first.md").write_text(original, encoding="utf-8")

    def test_guidance_section(self):
        text = submodule("hooks").guidance_section({})
        self.assertTrue(text.startswith("# Everyday guidance"))
        self.assertLessEqual(len(text), 4000)


class StepNotes(TempHomes):
    def step(self, tool="web_search", result=None, key="turn-1", n=None):
        hooks = submodule("hooks")
        result = result if result is not None else f"result {n} " + "x" * 50
        return hooks.notes_for_step_result(turn_id=key, tool_name=tool, result=result)

    def test_reminder_after_12_steps_then_every_8(self):
        reminded = [n for n in range(1, 30) if self.step(n=n)]
        self.assertEqual(reminded, [12, 20, 28])
        twelfth = [self.step(key="turn-2", n=i) for i in range(1, 13)][-1]
        self.assertIn("this is step 12 on the user's request", twelfth)

    def test_requests_are_counted_separately(self):
        for n in range(1, 12):
            self.step(key="a", n=n)
        self.assertIsNone(self.step(key="b", n=1))
        self.assertIsNotNone(self.step(key="a", n=12))

    def test_same_result_noted_from_third_time_and_stopped_from_fifth(self):
        hooks = submodule("hooks")
        same = "The transcription failed: unsupported audio format, please convert the file first."
        outcomes = [self.step(tool="terminal", result=same) for _ in range(5)]
        self.assertIsNone(outcomes[0])
        self.assertIsNone(outcomes[1])
        self.assertIn("3rd time terminal", outcomes[2])
        self.assertIn("5th time", outcomes[4])
        block = hooks.stop_repeated_step(turn_id="turn-1", tool_name="terminal")
        self.assertEqual(block["action"], "block")
        self.assertIsNone(hooks.stop_repeated_step(turn_id="turn-1", tool_name="web_search"))
        self.assertIsNone(hooks.stop_repeated_step(turn_id="turn-2", tool_name="terminal"))

    def test_same_output_inside_different_wrappers_counts(self):
        out = "ffmpeg: input file is not a valid audio stream, stopping here"
        for exit_code in (1, 2, 3):
            result = json.dumps({"output": out, "exit_code": exit_code})
            note = self.step(tool="terminal", result=result)
        self.assertIn("3rd time", note)

    def test_short_results_and_checking_tools_never_count(self):
        for _ in range(6):
            self.assertIsNone(self.step(tool="terminal", result="done"))
        long = "Process 4242 still running, 10 lines of output so far, nothing new."
        for _ in range(6):
            self.assertIsNone(self.step(tool="process_manage", result=long, key="poll"))
        hooks = submodule("hooks")
        self.assertIsNone(hooks.stop_repeated_step(turn_id="poll", tool_name="process_manage"))


class FakeAdapter:
    def __init__(self):
        self.sent = []

    async def send(self, chat_id, text):
        self.sent.append((chat_id, text))


class FakeGateway:
    def __init__(self, running=True):
        self.adapters = {"bluebubbles": FakeAdapter()}
        self.running = running

    def _is_session_running(self, key):
        return self.running


class StatusLine(TempHomes):
    def run_message(self, gateway, messages):
        """Feed messages to the two gateway hooks inside an event loop, then wait out the timer."""
        import asyncio
        hooks = submodule("hooks")
        hooks.STATUS_AFTER = 0.05

        async def scenario():
            for text in messages:
                hooks.remember_gateway(gateway=gateway)
                hooks.start_status_timer(platform="bluebubbles", session_key="key", text=text,
                                         source={"chat_id": "chat-1"})
                await asyncio.sleep(0.01)
            await asyncio.sleep(0.2)

        asyncio.run(scenario())
        return gateway.adapters["bluebubbles"].sent

    def test_one_line_when_an_answer_takes_a_while(self):
        sent = self.run_message(FakeGateway(running=True), ["what's on this weekend?"])
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0][0], "chat-1")
        self.assertTrue(sent[0][1].startswith("⏳"))

    def test_nothing_when_already_answered(self):
        self.assertEqual(self.run_message(FakeGateway(running=False), ["hi"]), [])

    def test_one_line_for_messages_sent_in_a_row(self):
        self.assertEqual(len(self.run_message(FakeGateway(running=True), ["one", "two", "three"])), 1)

    def test_nothing_when_the_chat_shows_typing(self):
        gateway = FakeGateway(running=True)
        adapter = gateway.adapters["bluebubbles"]
        adapter._private_api_enabled = adapter._helper_connected = True
        self.assertEqual(self.run_message(gateway, ["hi"]), [])

    def test_lines_rotate_without_recent_repeats(self):
        hooks = submodule("hooks")
        picked = [hooks._pick_status_line() for _ in range(40)]
        self.assertTrue(all(line.startswith("⏳") for line in picked))
        for i in range(5, len(picked)):
            self.assertNotIn(picked[i], picked[i - 5:i])

    def test_no_timer_for_commands_other_chats_or_before_the_gateway_is_known(self):
        hooks = submodule("hooks")
        hooks.start_status_timer(platform="bluebubbles", session_key="k", source={"chat_id": "c"}, text="/new")
        hooks.start_status_timer(platform="telegram", session_key="k", source={"chat_id": "c"}, text="hi")
        hooks.start_status_timer(platform="bluebubbles", session_key="k", source={"chat_id": "c"}, text="hi")
        self.assertEqual(hooks._latest, {})


if __name__ == "__main__":
    unittest.main()
