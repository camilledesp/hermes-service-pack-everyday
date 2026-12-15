"""Setup, undo and status: the parts of the pack that change Hermes's own settings.

Nothing here runs by itself. Setup is explained first and applied only when the person says yes
(``/everyday setup yes`` in a chat, or ``hermes everyday setup --yes`` in a terminal). It:

1. backs up config.yaml (to the pack's data folder, settings-backups/),
2. changes a few settings, only those still at Hermes's defaults (anything the person chose
   themselves is left alone), with Hermes's own settings writer,
3. copies the two night-review scripts into Hermes's scripts folder (routines can only run
   scripts from there) and creates the "Memory night review" routine with Hermes's own
   routine tool,
4. records what it changed and what was there before (setup.json), so undo can put it back.

Running setup again is safe: it only changes what isn't set up yet, and updates the scripts and
the routine after the pack itself was updated. Undo restores every setting setup changed (unless
the person changed it again since), removes the routine and the copied scripts, and leaves the
person's profile untouched.

Hermes internals used here (see MAINTAINING.md): hermes_cli.config (public), and
hermes_cli.config_backend.write_config_keys, tools.cronjob_tools.cronjob and cron.jobs (not
part of Hermes's published plugin API; the tests check them).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from . import paths

_UNSET = object()  # "no change needed"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def pack_version() -> str:
    try:
        for line in (paths.PLUGIN / "plugin.yaml").read_text(encoding="utf-8").splitlines():
            if line.startswith("version:"):
                return line.split(":", 1)[1].strip().strip('"\'')
    except OSError:
        pass
    return "unknown"


def _get(cfg: Any, dotted: str, default: Any = None) -> Any:
    node = cfg
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node


def _config_read():
    from hermes_cli.config import get_config_path, load_config_readonly, read_raw_config_readonly
    return Path(get_config_path()), load_config_readonly(), read_raw_config_readonly()


def _config_write(updates: dict[str, Any]) -> None:
    """Several dotted keys in one write; None removes a key, so Hermes's default applies again.
    The same writer `hermes config set` uses, so comments and the rest of the file are kept."""
    from hermes_cli.config import get_config_path
    from hermes_cli.config_backend import write_config_keys
    write_config_keys(Path(get_config_path()), updates)


# ── Settings ──────────────────────────────────────────────────────────────────

# Keys for web services Hermes picks by itself when one is present.
_WEB_KEY_NAMES = (
    "TAVILY_API_KEY", "PERPLEXITY_API_KEY", "EXA_API_KEY", "PARALLEL_API_KEY", "KEENABLE_API_KEY",
    "FIRECRAWL_API_KEY", "FIRECRAWL_API_URL", "SEARXNG_URL", "BRAVE_SEARCH_API_KEY",
)


def _has_secret(name: str) -> bool | None:
    """Whether Hermes has a value for this key for the active assistant, asked through Hermes's own
    profile-scoped secret lookup (``agent.secret_scope.get_secret``). Only presence is checked: the
    value is never kept, shown, logged or sent. The pack never opens ``.env`` or any other credential
    store, and never reads the process environment itself.

    None when Hermes can't answer for this assistant here (no profile scope is active while Hermes
    serves several assistants from one process): the caller then leaves the setting alone."""
    try:
        from agent.secret_scope import UnscopedSecretError, get_secret
    except ImportError:
        return None
    try:
        return bool((get_secret(name) or "").strip())
    except UnscopedSecretError:
        return None


def _memory_notes_length() -> int:
    try:
        return len((paths.memories_dir() / "MEMORY.md").read_text(encoding="utf-8"))
    except OSError:
        return 0


@dataclass
class Setting:
    key: str
    label: str   # a few words, for lists
    what: str    # one sentence: what the person gets
    decide: Callable[[dict, dict], tuple[Any, str]]  # (effective, raw config) -> (new value or _UNSET, why not)


def _timestamps(cfg: dict, raw: dict) -> tuple[Any, str]:
    return (True, "") if not _get(cfg, "gateway.message_timestamps.enabled") else (_UNSET, "already on")


def _past_chat_search(cfg: dict, raw: dict) -> tuple[Any, str]:
    defer = _get(cfg, "tools.tool_search.defer")
    if isinstance(defer, list) and "session_search" in defer:
        return [tool for tool in defer if tool != "session_search"], ""
    return _UNSET, "already always available"


def _tidy_long_chats(cfg: dict, raw: dict) -> tuple[Any, str]:
    current = _get(cfg, "compression.idle_compact_after_seconds") or 0
    return (3600, "") if not current else (_UNSET, f"you already set it ({current} seconds)")


def _web_reader(cfg: dict, raw: dict) -> tuple[Any, str]:
    for key in ("backend", "search_backend", "extract_backend"):
        if _get(raw, f"web.{key}"):
            return _UNSET, f"you already chose a web service (web.{key}: {_get(raw, f'web.{key}')})"
    if _get(raw, "web.use_gateway"):
        return _UNSET, "you use a managed web service (web.use_gateway)"
    unknown = False
    for name in _WEB_KEY_NAMES:
        found = _has_secret(name)
        if found:
            return _UNSET, f"you have a key for a web service ({name}), and Hermes uses it"
        unknown = unknown or found is None
    if unknown:
        return _UNSET, "Hermes couldn't tell here whether you have a key for a web service, so it stays as it is"
    return "firecrawl", ""


def _card_room(cfg: dict, raw: dict) -> tuple[Any, str]:
    current = _get(cfg, "memory.user_char_limit") or 0
    return (2500, "") if current < 2500 else (_UNSET, f"already {current} characters")


def _hermes_notes_room(cfg: dict, raw: dict) -> tuple[Any, str]:
    current = _get(cfg, "memory.memory_char_limit") or 0
    if current <= 1200:
        return _UNSET, f"already {current} characters"
    used = _memory_notes_length()
    if used > 1200:
        return _UNSET, f"the notes already hold {used} characters, so the limit stays at {current} for now"
    return 1200, ""


def _daytime_memory_check(cfg: dict, raw: dict) -> tuple[Any, str]:
    return (0, "") if _get(cfg, "memory.nudge_interval") else (_UNSET, "already off")


def _voice_language(cfg: dict, raw: dict) -> tuple[Any, str]:
    current = _get(cfg, "stt.language")
    if current == "en":
        return "", ""
    return _UNSET, "already automatic" if not current else f"you set it to {current!r}"


SETTINGS: list[Setting] = [
    Setting("gateway.message_timestamps.enabled", "Message times",
            "Hermes sees the real date and time of every message, not just the day the conversation started.",
            _timestamps),
    Setting("tools.tool_search.defer", "Past-chat search",
            "Past-chat search is always at hand, so \"what did I tell you last week?\" gets looked up "
            "instead of \"I don't know\".",
            _past_chat_search),
    Setting("compression.idle_compact_after_seconds", "Tidying long chats",
            "After an hour of quiet, the older part of a long chat is summarized, so stale answers aren't "
            "repeated (nothing is lost: it stays searchable).",
            _tidy_long_chats),
    Setting("web.backend", "Reading web pages",
            "Web search and page reading go through Firecrawl's free mode (no account, no key), so pages "
            "actually get read instead of Hermes falling back to the slow browser.",
            _web_reader),
    Setting("memory.user_char_limit", "Room for your profile",
            "More room for your profile (what Hermes knows about you): 2,500 characters.",
            _card_room),
    Setting("memory.memory_char_limit", "Room for Hermes's own notes",
            "Hermes's own notes stay short (1,200 characters), so they don't crowd out what matters.",
            _hermes_notes_room),
    Setting("memory.nudge_interval", "Daytime memory check",
            "Hermes's in-chat memory check (every few messages) is switched off: the nightly review does "
            "that job with the whole day in view (Hermes still saves straight away when you ask it to).",
            _daytime_memory_check),
    Setting("stt.language", "Voice message language",
            "Voice messages are understood in any language (detected automatically), not only English.",
            _voice_language),
]
_LABELS = {setting.key: setting.label for setting in SETTINGS}


# ── The night review routine ──────────────────────────────────────────────────

ROUTINE_NAME = "Memory night review"
ROUTINE_SCHEDULE = "17 3 * * *"  # 3:17 at night: when nobody is chatting, and off the busy full hour
ROUTINE_FIELDS = {
    "prompt": ("Nightly memory review. Follow the memory-night-review skill. The chats since your last "
               "review are in the script output; ignore any monitor diff. Use only the memory tool."),
    "skills": [f"{paths.PLUGIN_NAME}:memory-night-review"],
    "script": "everyday_memory_night_gather.py",
    "monitor_script": "everyday_memory_night_check.py",
    "enabled_toolsets": ["memory"],
    "deliver": "inbox",
    "failure_deliver": "local",
    "catch_up": False,
    "wrap_response": False,
}
# What undo puts back when setup changed a routine that already existed.
_RESTORABLE = (*ROUTINE_FIELDS, "skill")


def _cron(**kwargs: Any) -> dict:
    """Create, update or remove a routine with Hermes's own routine tool (the one Hermes uses when
    asked to set up a routine), so every check Hermes makes on a routine applies here too."""
    from tools.cronjob_tools import cronjob
    result = cronjob(**kwargs)
    try:
        return json.loads(result)
    except (TypeError, ValueError):
        return {"success": False, "error": str(result)}


def find_routine() -> Optional[dict]:
    """The stored "Memory night review" routine, if there is one (paused ones included)."""
    from cron.jobs import list_jobs
    return next((job for job in list_jobs(include_disabled=True) if job.get("name") == ROUTINE_NAME), None)


def _restore_routine(job_id: str, before: dict) -> bool:
    """Put a routine's fields back exactly as they were stored before setup changed them."""
    from cron.jobs import update_job
    return update_job(job_id, dict(before)) is not None


# ── The scripts the routine runs ──────────────────────────────────────────────

def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def outdated_scripts() -> list[str]:
    """Night-review scripts missing from Hermes's scripts folder, or older than the pack's copy."""
    target = paths.scripts_dir()
    return [src.name for src in sorted(paths.SHIPPED_SCRIPTS.glob("*.py"))
            if not (target / src.name).exists() or _sha(target / src.name) != _sha(src)]


def _install_scripts() -> dict[str, str]:
    target = paths.scripts_dir()
    target.mkdir(parents=True, exist_ok=True)
    installed = {}
    for src in sorted(paths.SHIPPED_SCRIPTS.glob("*.py")):
        if not (target / src.name).exists() or _sha(target / src.name) != _sha(src):
            shutil.copy2(src, target / src.name)
        installed[src.name] = _sha(target / src.name)
    return installed


# ── The plan ──────────────────────────────────────────────────────────────────

@dataclass
class Plan:
    changes: list[tuple[Setting, Any, Any]] = field(default_factory=list)  # (setting, raw value before, new value)
    kept: list[tuple[Setting, str]] = field(default_factory=list)          # (setting, why it stays)
    routine: str = ""                  # "create", "update", or "" when it's already right
    routine_job: Optional[dict] = None
    scripts: list[str] = field(default_factory=list)  # scripts to copy or refresh

    @property
    def nothing_to_do(self) -> bool:
        return not (self.changes or self.routine or self.scripts)


def make_plan() -> Plan:
    _path, effective, raw = _config_read()
    applied = (load_record() or {}).get("settings") or {}
    plan = Plan()
    for setting in SETTINGS:
        new, why = setting.decide(effective, raw)
        if new is _UNSET:
            entry = applied.get(setting.key)
            if entry and _get(raw, setting.key, None) == entry.get("after"):
                why = "set by this pack's setup"
            plan.kept.append((setting, why))
        else:
            plan.changes.append((setting, _get(raw, setting.key, None), new))
    job = find_routine()
    plan.routine_job = job
    plan.routine = "create" if job is None else (
        "update" if any(job.get(key) != value for key, value in ROUTINE_FIELDS.items()) else "")
    plan.scripts = outdated_scripts()
    return plan


# ── Records ───────────────────────────────────────────────────────────────────

def _record_path() -> Path:
    return paths.data_dir() / paths.SETUP_RECORD


def load_record() -> Optional[dict]:
    try:
        record = json.loads(_record_path().read_text(encoding="utf-8"))
        return record if isinstance(record, dict) else None
    except (OSError, ValueError):
        return None


def _save_record(record: dict) -> None:
    path = _record_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _backup_settings(reason: str) -> Path:
    config_path, _effective, _raw = _config_read()
    folder = paths.data_dir() / paths.SETTINGS_BACKUPS
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / f"config-{_stamp()}-{reason}.yaml"
    if config_path.exists():
        shutil.copy2(config_path, dest)
    return dest


def _migrate_legacy() -> list[str]:
    """Carry over what an early, pre-plugin version of the pack recorded in ~/.hermes/service-pack/.
    Copies only; the old folder is left as it was."""
    legacy = paths.hermes_home() / paths.LEGACY_PACK
    if not legacy.is_dir():
        return []
    data, carried = paths.data_dir(), []
    for old, new, what in (
            (legacy / "memory-night-state.json", data / paths.NIGHT_STATE, "the night review's bookmark"),
            (legacy / "onboarding-state.json", data / paths.ONBOARDING_RECORD, "the record that the setup chat was offered")):
        if old.exists() and not new.exists():
            shutil.copy2(old, new)
            carried.append(what)
    old_backups, new_backups = legacy / "memory-backups", data / paths.MEMORY_BACKUPS
    if old_backups.is_dir():
        new_backups.mkdir(parents=True, exist_ok=True)
        copied = 0
        for snapshot in sorted(p for p in old_backups.iterdir() if p.is_dir()):
            if not (new_backups / snapshot.name).exists():
                shutil.copytree(snapshot, new_backups / snapshot.name)
                copied += 1
        if copied:
            carried.append(f"{copied} nightly backup(s) of the memory notes")
    return carried


# ── Setup ─────────────────────────────────────────────────────────────────────

def describe_plan(plan: Plan, how_to_apply: str) -> str:
    lines = ["Everyday Service Pack: setup", ""]
    if plan.nothing_to_do:
        lines.append("Everything is already set up. Nothing would change.")
    else:
        lines.append("This would change:")
        lines += [f"- {setting.what}" for setting, _before, _new in plan.changes]
        if plan.routine == "create":
            lines.append("- A nightly routine, \"Memory night review\", keeps your profile up to date "
                         "while nobody is chatting (only after days you chatted). A backup of the notes is "
                         "saved first, and changes show up in the Hermes Inbox.")
        elif plan.routine == "update":
            lines.append("- The \"Memory night review\" routine is brought up to date with this version of the pack.")
        if plan.scripts and plan.routine != "create":
            lines.append("- The night review's two scripts are brought up to date in Hermes's scripts folder.")
    if plan.kept:
        lines += ["", "Left as they are:"]
        lines += [f"- {setting.label}: {why}." for setting, why in plan.kept]
    if not plan.nothing_to_do:
        lines += ["", "Your settings file is backed up first, and /everyday undo puts everything back.", how_to_apply]
    return "\n".join(lines)


def apply_setup() -> str:
    plan = make_plan()
    if plan.nothing_to_do:
        return "Everyday Service Pack: everything is already set up. Nothing changed."
    record = load_record() or {}
    record.setdefault("settings", {})
    record.setdefault("routine", None)
    record.setdefault("scripts", {})
    backup = _backup_settings("before-setup")
    carried = _migrate_legacy()
    done: list[str] = []

    if plan.changes:
        _config_write({setting.key: new for setting, _before, new in plan.changes})
        for setting, before, new in plan.changes:
            entry = record["settings"].get(setting.key)
            # Run again after a partial undo: keep the value from before the first setup.
            record["settings"][setting.key] = {"before": entry["before"] if entry else before, "after": new}
        _save_record(record)  # saved straight away, so undo works even if a later step fails
        done += [f"- {setting.what}" for setting, _b, _n in plan.changes]

    record["scripts"] = _install_scripts()
    _save_record(record)
    if plan.scripts and plan.routine != "create":
        done.append("- Brought the night review's two scripts up to date.")

    if plan.routine == "create":
        created = _cron(action="create", name=ROUTINE_NAME, schedule=ROUTINE_SCHEDULE, **ROUTINE_FIELDS)
        if not created.get("success"):
            raise RuntimeError(f"Hermes didn't accept the night routine: {created.get('error') or created}")
        record["routine"] = {"job_id": str(created.get("job_id") or ""), "action": "created", "before": None}
        done.append("- Created the \"Memory night review\" routine: every night at 3:17, skipped after days "
                    "without chats.")
    elif plan.routine == "update" and plan.routine_job:
        job_id = str(plan.routine_job["id"])
        before = {key: plan.routine_job.get(key) for key in _RESTORABLE}
        updated = _cron(action="update", job_id=job_id, **ROUTINE_FIELDS)
        if not updated.get("success"):
            raise RuntimeError(f"Hermes didn't accept the routine update: {updated.get('error') or updated}")
        previous = record.get("routine") or {}
        if previous.get("job_id") != job_id or previous.get("action") not in ("created", "updated"):
            previous = {"job_id": job_id, "action": "updated", "before": before}
        record["routine"] = previous  # a routine setup made or changed earlier keeps its first record
        done.append("- Brought the \"Memory night review\" routine up to date.")
    elif plan.routine_job and not record.get("routine"):
        # Already exactly as the pack sets it, but not by this setup: undo leaves it alone.
        record["routine"] = {"job_id": str(plan.routine_job["id"]), "action": "found", "before": None}

    record.update({"pack_version": pack_version(), "applied_at": _now(),
                   "last_settings_backup": backup.name})
    _save_record(record)

    lines = ["Everyday Service Pack: setup done.", ""]
    lines += done
    if carried:
        lines.append(f"- Carried over from the earlier version of the pack: {', '.join(carried)}.")
    lines += ["", f"Your settings from before are saved in the pack's data folder ({backup.name}). "
              "/everyday undo puts everything back.",
              "Start a new conversation (/new) to use them. If something doesn't seem to apply, restart Hermes once."]
    return "\n".join(lines)


# ── Undo ──────────────────────────────────────────────────────────────────────

def describe_undo() -> str:
    record = load_record()
    if not record:
        return "The Everyday setup hasn't been applied, so there's nothing to undo."
    lines = ["Undo the Everyday setup. This would put back:", ""]
    lines += [f"- {_LABELS.get(key, key)}" for key in record.get("settings", {})]
    action = (record.get("routine") or {}).get("action")
    if action == "created":
        lines.append("- No \"Memory night review\" routine (it's removed, with its two scripts)")
    elif action == "updated":
        lines.append("- The \"Memory night review\" routine as it was before")
    lines += ["", "Your profile and the Hermes folder stay as they are (the folder only holds "
              "shortcuts; you can delete it yourself). Your settings file is backed up first.",
              "To go ahead: /everyday undo yes (in a terminal: hermes everyday undo --yes)."]
    return "\n".join(lines)


def _drop_empty_sections(removed_keys: list[str]) -> None:
    """After keys are removed, remove the sections they leave empty (``stt: {}``), deepest first,
    so the settings file reads as it did before setup. An empty section and a missing one mean
    the same to Hermes: its defaults."""
    parents = {".".join(key.split(".")[:depth]) for key in removed_keys for depth in range(1, key.count(".") + 1)}
    for parent in sorted(parents, key=lambda p: p.count("."), reverse=True):
        _path, _effective, raw = _config_read()
        if _get(raw, parent, None) == {}:
            _config_write({parent: None})


def apply_undo() -> str:
    record = load_record()
    if not record:
        return "The Everyday setup hasn't been applied, so there's nothing to undo."
    backup = _backup_settings("before-undo")
    _path, _effective, raw = _config_read()
    restore, left = {}, []
    for key, entry in record.get("settings", {}).items():
        if _get(raw, key, None) == entry.get("after"):
            restore[key] = entry.get("before")  # None removes the key, so Hermes's default applies again
        else:
            left.append(key)
    if restore:
        _config_write(restore)
        _drop_empty_sections([key for key, value in restore.items() if value is None])

    lines = ["Everyday Service Pack: setup undone.", ""]
    lines += [f"- Put back: {_LABELS.get(key, key)}" for key in restore]
    lines += [f"- Left as it is: {_LABELS.get(key, key)} (it was changed again after setup)" for key in left]

    routine = record.get("routine") or {}
    job_id, action = routine.get("job_id"), routine.get("action")
    if job_id and action == "created":
        result = _cron(action="remove", job_id=job_id)
        lines.append("- Removed the \"Memory night review\" routine" if result.get("success")
                     else f"- Couldn't remove the \"Memory night review\" routine ({result.get('error')}); "
                          f"remove it in Hermes's routines")
    elif job_id and action == "updated" and routine.get("before"):
        lines.append("- Put the \"Memory night review\" routine back as it was" if _restore_routine(job_id, routine["before"])
                     else "- Couldn't find the \"Memory night review\" routine to put it back")

    if action != "found":  # a routine setup didn't make may still need the scripts
        for name, sha in (record.get("scripts") or {}).items():
            target = paths.scripts_dir() / name
            if target.exists() and _sha(target) == sha:
                target.unlink()
                lines.append(f"- Removed the script {name}")

    os.replace(_record_path(), paths.data_dir() / f"setup-undone-{_stamp()}.json")
    lines += ["", f"Your settings from before this undo are saved in the pack's data folder ({backup.name}).",
              "Start a new conversation (/new). If something doesn't seem to apply, restart Hermes once. To remove "
              "the pack itself, switch off the plugin service-pack-everyday."]
    return "\n".join(lines)


# ── Status ────────────────────────────────────────────────────────────────────

def status() -> str:
    from . import folder
    lines = [f"Everyday Service Pack {pack_version()}", ""]
    record = load_record()
    lines.append(f"Setup: applied on {str(record.get('applied_at', ''))[:10]}" if record
                 else "Setup: not applied yet (/everyday setup shows what it would change)")
    try:
        plan = make_plan()
        pending = [setting.label for setting, _b, _n in plan.changes]
        lines.append("Settings: as the pack recommends" if not pending
                     else f"Settings not applied: {', '.join(pending)}")
        job = plan.routine_job
        if job is None:
            lines.append("Night review: not set up")
        else:
            state = "needs updating (/everyday setup)" if plan.routine == "update" or plan.scripts else "set up"
            if not job.get("enabled", True):
                state += ", paused"
            lines.append(f"Night review: {state}; next run {str(job.get('next_run_at') or '?')[:16]}, "
                         f"last run {str(job.get('last_run_at') or 'not yet')[:16]} "
                         f"({job.get('last_status') or 'no result yet'})")
    except Exception as exc:  # the status report must never fail
        lines.append(f"Settings: couldn't be read ({exc})")
    offered = ((paths.data_dir() / paths.ONBOARDING_RECORD).exists()
               or (paths.hermes_home() / paths.LEGACY_PACK / "onboarding-state.json").exists())
    lines.append("Setup chat: offered" if offered else "Setup chat: not offered yet (it's offered in the first chat)")
    lines.append(f"Hermes folder: {folder.check()}")
    lines.append(f"Pack's data folder: {paths.data_dir()}")
    return "\n".join(lines)
