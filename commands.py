"""The /everyday command (in any chat) and `hermes everyday` (in a terminal). Same actions, same words.

    status          what's set up, what isn't, where things are
    setup           explain what setup would change; nothing changes yet
    setup yes       apply it (terminal: --yes)
    undo            explain what undo would put back; nothing changes yet
    undo yes        put it back (terminal: --yes)
    folder          make or repair the visible Hermes folder
    help            this list
"""
from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger("hermes_plugins.service_pack_everyday")

HELP = """Everyday Service Pack

/everyday status     what's set up, and where things are
/everyday setup      see what setup would change (nothing changes yet)
/everyday setup yes  apply it
/everyday undo       see what undo would put back (nothing changes yet)
/everyday undo yes   put it back
/everyday folder     make or repair the Hermes folder in your home folder

In a terminal: hermes everyday status | setup [--yes] | undo [--yes] | folder"""

ACTIONS = ("status", "setup", "undo", "folder", "help")


def run(action: str, confirmed: bool, *, in_terminal: bool) -> str:
    from . import folder, pack_setup
    try:
        if action == "status":
            return pack_setup.status()
        if action == "setup":
            if confirmed:
                return pack_setup.apply_setup()
            how = ("To go ahead: hermes everyday setup --yes" if in_terminal
                   else "To go ahead: /everyday setup yes")
            return pack_setup.describe_plan(pack_setup.make_plan(), how)
        if action == "undo":
            return pack_setup.apply_undo() if confirmed else pack_setup.describe_undo()
        if action == "folder":
            return "\n".join(folder.make_or_repair())
        return HELP
    except Exception as exc:  # say what went wrong in plain words; the details go to Hermes's log
        log.exception("service pack: /everyday %s failed", action)
        return (f"Everyday Service Pack: {action} stopped with an error ({exc}). Steps before it may have "
                f"finished: /everyday status shows where things stand. Details are in Hermes's logs.")


def slash_command(raw_args: str) -> str:
    """/everyday <action> [yes]"""
    words = (raw_args or "").lower().split()
    action = words[0] if words else "help"
    if action not in ACTIONS:
        return f"Unknown action \"{action}\".\n\n{HELP}"
    confirmed = len(words) > 1 and words[1] in {"yes", "--yes", "y", "oui"}
    return run(action, confirmed, in_terminal=False)


def cli_setup(parser: Any) -> None:
    """hermes everyday <action> [--yes]"""
    subs = parser.add_subparsers(dest="everyday_action")
    subs.add_parser("status", help="what's set up, and where things are")
    for name, what in (("setup", "apply the pack's settings and nightly routine"),
                       ("undo", "put back what setup changed")):
        sub = subs.add_parser(name, help=f"show what {name} would change; with --yes, {what}")
        sub.add_argument("--yes", action="store_true", help=f"{what} (without it, nothing changes)")
    subs.add_parser("folder", help="make or repair the visible Hermes folder")
    parser.set_defaults(func=cli_handler)


def cli_handler(args: Any) -> int:
    action = getattr(args, "everyday_action", None) or "help"
    print(run(action, bool(getattr(args, "yes", False)), in_terminal=True))
    return 0
