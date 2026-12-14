"""What the pack adds to Hermes's conversations. Every text lives in texts/ and can be edited.

To every new conversation's instructions:
- guidance.md: the 11 everyday principles (a system prompt section).

Next to each message a person sends (``pre_llm_call``; never for routines or helper agents,
which can't ask anyone anything):
- ask-first.md: "ask the two or three things that matter before guessing". Rules in the
  instructions lose to the newest message; a note right next to it doesn't.
- voice-note.md: only when the message is a voice message Hermes already transcribed (Hermes
  shows it as a quoted line followed by ``[User sent audio: <path>]``), so the model answers
  what was said instead of processing the audio again.
- onboarding-offer.md: once ever, the first time someone chats after installing, so Hermes
  offers the short getting-to-know-you setup.

While Hermes works on one request:
- step-reminder.md: added to a step's result after 12 steps, then every 8: answer now, or stop
  and say what you found.
- The repeat stop: when one tool returns exactly the same result again and again in one request
  (even with different arguments, which Hermes's own loop guard doesn't count), a note says so
  the 3rd time, and from the 5th that tool isn't run again for the request.

In chats with no "typing..." bubble (iMessage without BlueBubbles' Private API helper, SMS):
- status-lines.md: one short "on it" line when an answer takes more than 10 seconds. Once per
  message, picked at random, never one of the last five used. Quick answers get nothing.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import re
import threading
import weakref
from datetime import datetime, timezone
from typing import Any, Mapping

from . import paths

log = logging.getLogger("hermes_plugins.service_pack_everyday")


# ── Instructions for every new conversation ───────────────────────────────────

def guidance_section(info: Mapping[str, Any]) -> str:
    return paths.read_text("guidance.md")


# ── Notes next to each message ────────────────────────────────────────────────

# Hermes's own format for a transcribed voice clip: '"<transcript>"' then '[User sent audio: <path>]'.
_VOICE_TRANSCRIPT = re.compile(r'"[^\n]*"[ \t]*\n\[User sent audio: [^\]\n]+\]')
_offer_lock = threading.Lock()


def _message_text(message: Any) -> str:
    if isinstance(message, str):
        return message
    if isinstance(message, list):  # a message with an attachment: a list of content parts
        return "\n".join(str(p.get("text") or "") for p in message if isinstance(p, dict))
    return ""


def _offer_setup_once() -> bool:
    """True the first time ever, and records it, so the setup chat is offered once, not every time.
    Deleting onboarding.json in the pack's data folder makes Hermes offer it again."""
    with _offer_lock:
        try:
            record = paths.data_dir() / paths.ONBOARDING_RECORD
            if record.exists():
                return False
            legacy = paths.hermes_home() / paths.LEGACY_PACK / "onboarding-state.json"
            if legacy.exists():  # offered by the earlier, pre-plugin version of the pack
                record.write_text(legacy.read_text(encoding="utf-8"), encoding="utf-8")
                return False
            record.write_text(json.dumps(
                {"offered_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}) + "\n")
            return True
        except OSError:
            return False  # can't record it: better not to offer it at every message


def notes_for_message(**kwargs: Any) -> dict[str, str] | None:
    """pre_llm_call: the notes attached next to a person's message."""
    platform = str(kwargs.get("platform") or "").lower()
    if platform in {"", "cron"} or kwargs.get("parent_session_id"):
        return None
    notes = [paths.read_text("ask-first.md").strip()]
    if _VOICE_TRANSCRIPT.search(_message_text(kwargs.get("user_message"))):
        notes.append(paths.read_text("voice-note.md").strip())
    offer = paths.read_text("onboarding-offer.md").strip()
    if offer and _offer_setup_once():
        notes.append(offer)
        log.info("service pack: offered the Everyday setup (first chat since install)")
    notes = [f"[{n}]" for n in notes if n]
    return {"context": "\n".join(notes)} if notes else None


# ── Long requests: the step reminder and the repeat stop ──────────────────────

FIRST_REMINDER_AT = 12  # steps on one request before the first reminder
REMINDER_EVERY = 8      # then again every this many steps
SAME_NOTE_AT = 3        # the same result from one tool this many times in a request: say so
SAME_STOP_AT = 5        # ...and from this many on, that tool isn't run again for the request
SAME_MIN_CHARS = 40     # shorter results (empty output, "done", "ok") never count as repeats
REPEATABLE = {"process_manage", "process", "todo", "todo_list"}  # checking on something repeats normally

_steps: dict[str, int] = {}
_same: dict[str, dict[tuple[str, str], int]] = {}
_stopped: dict[str, dict[str, int]] = {}
_steps_lock = threading.Lock()


def _ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _request_key(kwargs: Mapping[str, Any]) -> str:
    return str(kwargs.get("turn_id") or kwargs.get("task_id") or kwargs.get("session_id") or "")


def _result_fingerprint(tool: str, result: str) -> str | None:
    """What a result says, without its wrapper: terminal and code results are JSON with an "output"."""
    if tool in REPEATABLE or tool.endswith(("_poll", "_get_result")):
        return None
    core = result
    try:
        parsed = json.loads(result)
        if isinstance(parsed, dict) and "output" in parsed:
            core = str(parsed.get("output") or "")
    except (ValueError, TypeError):
        pass
    core = core.strip()
    if len(core) < SAME_MIN_CHARS:
        return None
    return hashlib.sha256(core.encode("utf-8", "replace")).hexdigest()


def notes_for_step_result(**kwargs: Any) -> str | None:
    """transform_tool_result: the step reminder after many steps, and a note when a tool keeps giving
    the same result (past SAME_STOP_AT, the tool is also marked so stop_repeated_step blocks it)."""
    key = _request_key(kwargs)
    result = kwargs.get("result")
    tool = str(kwargs.get("tool_name") or "")
    if not key or not isinstance(result, str):
        return None
    fingerprint = _result_fingerprint(tool, result) if tool else None
    with _steps_lock:
        if len(_steps) > 200:
            _steps.clear(); _same.clear(); _stopped.clear()
        steps = _steps.get(key, 0) + 1
        _steps[key] = steps
        same = 0
        if fingerprint:
            seen = _same.setdefault(key, {})
            same = seen.get((tool, fingerprint), 0) + 1
            seen[(tool, fingerprint)] = same
            if same >= SAME_STOP_AT:
                _stopped.setdefault(key, {})[tool] = same
    notes = []
    if same >= SAME_NOTE_AT:
        notes.append(
            f"Service pack note, not from the tool: this is the {_ordinal(same)} time {tool} has given "
            f"exactly this result for this request, so doing it again won't change it. Use what you "
            f"have: answer the user now, or try something genuinely different.")
        if same == SAME_STOP_AT:
            log.info("service pack: %s gave the same result %d times; stopping it for this request", tool, same)
    if steps >= FIRST_REMINDER_AT and not (steps - FIRST_REMINDER_AT) % REMINDER_EVERY:
        text = paths.read_text("step-reminder.md").strip()
        if text:
            notes.append(text.replace("{steps}", str(steps)))
    if not notes:
        return None
    return result + "".join(f"\n\n[{n}]" for n in notes)


def stop_repeated_step(**kwargs: Any) -> dict[str, str] | None:
    """pre_tool_call: don't run a tool again in a request where it keeps returning the same result."""
    key = _request_key(kwargs)
    tool = str(kwargs.get("tool_name") or "")
    with _steps_lock:
        count = _stopped.get(key, {}).get(tool)
    if not count:
        return None
    return {"action": "block", "message": (
        f"Service pack: not run. {tool} has already returned exactly the same result {count} times "
        f"for this request, and repeating it won't change anything. Answer the user now with what "
        f"you have; if something is still missing, say what it is and how they could check.")}


# ── "On it" status message ────────────────────────────────────────────────────

STATUS_AFTER = 10.0  # seconds without an answer before the one "on it" line
STATUS_PLATFORMS = {"bluebubbles", "photon", "sms"}  # chats that show no "typing..." bubble
_gateway: Any = None  # weak reference to Hermes's gateway, refreshed on each incoming message
_loop: Any = None     # the gateway's event loop
_latest: dict[str, int] = {}
_ticket = 0
_status_lock = threading.Lock()
_recent_lines: list[str] = []  # the last few lines sent, not picked again right away


def _pick_status_line() -> str:
    """One line of status-lines.md at random (blank lines and # notes ignored), avoiding recent ones."""
    lines = [l.strip() for l in paths.read_text("status-lines.md").splitlines()
             if l.strip() and not l.lstrip().startswith("#")]
    if not lines:
        return ""
    fresh = [l for l in lines if l not in _recent_lines] or lines
    line = random.choice(fresh)
    _recent_lines.append(line)
    del _recent_lines[:-min(5, max(len(lines) - 1, 0))]
    return line


def remember_gateway(**kwargs: Any) -> None:
    """pre_gateway_dispatch: keep a handle on Hermes's gateway and its event loop. Changes nothing."""
    global _gateway, _loop
    gateway = kwargs.get("gateway")
    if gateway is not None:
        try:
            _gateway = weakref.ref(gateway)
        except TypeError:
            _gateway = lambda: gateway  # noqa: E731
    try:
        _loop = asyncio.get_running_loop()
    except RuntimeError:
        pass
    return None


def start_status_timer(**kwargs: Any) -> None:
    """post_gateway_admission: a message is about to be answered; start the timer."""
    global _ticket
    platform = str(kwargs.get("platform") or "").lower()
    key = str(kwargs.get("session_key") or "")
    source = kwargs.get("source") if isinstance(kwargs.get("source"), dict) else {}
    chat_id = source.get("chat_id")
    if platform not in STATUS_PLATFORMS or not key or not chat_id:
        return None
    if str(kwargs.get("text") or "").lstrip().startswith("/"):
        return None  # commands such as /restart or /new
    loop = _loop
    if loop is None or loop.is_closed():
        return None
    with _status_lock:
        _ticket += 1
        ticket = _ticket
        if len(_latest) > 500:
            _latest.clear()
        _latest[key] = ticket
    asyncio.run_coroutine_threadsafe(_send_status_later(key, ticket, platform, str(chat_id)), loop)
    return None


async def _send_status_later(key: str, ticket: int, platform: str, chat_id: str) -> None:
    try:
        await asyncio.sleep(STATUS_AFTER)
        if _latest.get(key) != ticket:
            return  # a newer message took over; it has its own timer
        gateway = _gateway() if _gateway else None
        if gateway is None or getattr(gateway, "_draining", False) or getattr(gateway, "_restart_requested", False):
            return
        is_running = getattr(gateway, "_is_session_running", None)
        if not callable(is_running) or not is_running(key):
            return  # already answered
        adapters = getattr(gateway, "adapters", None) or {}
        adapter = next((a for p, a in adapters.items() if str(getattr(p, "value", p)).lower() == platform), None)
        if adapter is None:
            return
        if getattr(adapter, "_private_api_enabled", False) and getattr(adapter, "_helper_connected", False):
            return  # this chat already shows "typing..."
        text = _pick_status_line()
        if text:
            await adapter.send(chat_id, text)
            log.info("service pack: sent the one-time 'on it' text (%s)", platform)
    except asyncio.CancelledError:
        raise
    except Exception:  # if anything about Hermes's gateway changes, stay quiet rather than break
        log.debug("service pack: 'on it' text skipped", exc_info=True)
