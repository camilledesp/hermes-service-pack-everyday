"""Everyday Service Pack, a community plugin for Hermes Agent.

Makes a Hermes assistant dependable for everyday questions: it checks before it states, asks the
few things that matter, knows when to stop, understands voice messages, says it's on it when an
answer takes a while, and keeps a short, accurate profile of the person it helps.

What each part does, and why, is in docs/features.md. In code:

- hooks.py         the notes Hermes sees next to messages and step results, and the "on it" text
- pack_setup.py    the optional setup: a few Hermes settings and the nightly memory review routine,
                   explained first, applied only on a yes, undoable
- commands.py      /everyday in any chat, `hermes everyday` in a terminal
- folder.py        the visible "Hermes" folder of shortcuts
- texts/           every text Hermes reads, editable without touching code
- skills/          the setup chat (everyday-onboarding) and the nightly review (memory-night-review)
- scripts/         the night review's two helper scripts (setup copies them into Hermes's scripts folder)
"""
from __future__ import annotations

import json

from . import commands, hooks, paths

SKILLS = ("everyday-onboarding", "memory-night-review")


def _skill_header(skill_md) -> dict:
    """The two header lines Hermes needs when it lists a skill: its description and the systems it
    runs on. The pack's own SKILL.md files write them on one line each (a quoted description and
    a [list] of platforms), so a few lines of reading are enough."""
    header: dict = {}
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return header
    for line in lines[1:lines.index("---", 1)]:
        key, _sep, value = line.partition(":")
        value = value.strip()
        if key == "description":
            header["description"] = json.loads(value) if value.startswith('"') else value
        elif key == "platforms" and value.startswith("[") and value.endswith("]"):
            header["platforms"] = [p.strip() for p in value[1:-1].split(",") if p.strip()]
    return header


def register(ctx) -> None:
    ctx.register_hook("pre_llm_call", hooks.notes_for_message)
    ctx.register_hook("transform_tool_result", hooks.notes_for_step_result)
    ctx.register_hook("pre_tool_call", hooks.stop_repeated_step)
    ctx.register_hook("pre_gateway_dispatch", hooks.remember_gateway)
    ctx.register_hook("post_gateway_admission", hooks.start_status_timer)
    ctx.register_system_prompt_section(
        "service-pack-everyday", hooks.guidance_section, position="after_memory", max_chars=4000)
    for name in SKILLS:
        skill_md = paths.SKILLS / name / "SKILL.md"
        header = _skill_header(skill_md)
        ctx.register_skill(name, skill_md, description=str(header.get("description") or ""), frontmatter=header)
    ctx.register_command(
        "everyday", commands.slash_command,
        description="Everyday Service Pack: status, setup, undo, Hermes folder",
        args_hint="status|setup|undo|folder")
    ctx.register_cli_command(
        "everyday", "Everyday Service Pack: status, setup, undo, Hermes folder",
        commands.cli_setup, commands.cli_handler)
