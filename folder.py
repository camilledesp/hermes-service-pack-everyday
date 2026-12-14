"""The visible Hermes folder: one folder in the home folder where the person can see what Hermes
keeps about them and how it's set up, without digging into Hermes's hidden folder.

It holds only shortcuts (symbolic links) to the real files, so there's only ever one copy and
nothing to keep in sync. Making it again is always safe: it adds what's missing, repairs shortcuts
that point to the wrong place, removes shortcuts the pack used to make under an older name, and
never deletes or overwrites a real file.

Each Hermes assistant on a computer gets its own folder: "Hermes" for the main one, and
"Hermes (<name>)" for one made with `hermes profile create <name>`, so two assistants never point
the same folder at each other's files.
"""
from __future__ import annotations

import os
from pathlib import Path

from . import paths

# Shortcut names the pack used before, and what replaced them. Removed only when they are shortcuts.
RETIRED = {"About me.md": "My profile.md"}


def _user_home() -> Path:
    """The person's real home folder. Hermes can point HOME elsewhere for the commands it runs,
    so ask Hermes for the real one first."""
    try:
        from hermes_constants import get_real_home
        return Path(get_real_home())
    except Exception:
        return Path.home()


def _assistant_name() -> str | None:
    """The name of this Hermes assistant when it isn't the main one (a Hermes "profile"), else None."""
    try:
        from hermes_constants import profile_name_for_home
        name = profile_name_for_home(paths.hermes_home())
    except Exception:
        return None
    return name if name and name != "default" else None


def folder_path() -> Path:
    name = _assistant_name()
    return _user_home() / (f"Hermes ({name})" if name else "Hermes")


def shortcuts() -> list[tuple[str, Path]]:
    """(name in the visible folder, real file or folder it points to)."""
    home = paths.hermes_home()
    return [
        ("Start here.md", paths.TEXTS / "start-here.md"),
        ("My profile.md", paths.memories_dir() / "USER.md"),
        ("Hermes notes.md", paths.memories_dir() / "MEMORY.md"),
        ("Hermes personality.md", home / "SOUL.md"),
        ("Everyday guidance.md", paths.TEXTS / "guidance.md"),
        ("What changed.md", paths.PLUGIN / "CHANGELOG.md"),
        ("Memory backups", paths.data_dir() / paths.MEMORY_BACKUPS),
    ]


def _points_to(link: Path, target: Path) -> bool:
    return link.is_symlink() and Path(os.readlink(link)) == target


def make_or_repair() -> list[str]:
    """Create or repair the folder; returns one plain line per item."""
    folder = folder_path()
    created = not folder.exists()
    folder.mkdir(exist_ok=True)
    (paths.data_dir() / paths.MEMORY_BACKUPS).mkdir(parents=True, exist_ok=True)
    # The path is quoted: a second assistant's folder is called "Hermes (name)", and an unquoted
    # "(name)" reads like a remark rather than part of the folder's name.
    lines = [f'Hermes folder: "{folder}"' + (", made just now" if created else ", already there")]
    for name, target in shortcuts():
        link = folder / name
        if not target.exists():
            lines.append(f"- {name}: skipped, {target} doesn't exist yet")
            continue
        if link.is_symlink():
            if _points_to(link, target):
                lines.append(f"- {name}: ok")
                continue
            link.unlink()
            link.symlink_to(target)
            lines.append(f"- {name}: repaired (now points to {target})")
        elif link.exists():
            # A real file or folder: probably an app saved a copy over the shortcut. Never touch it.
            lines.append(f"- {name}: is a separate copy, not a shortcut, so Hermes doesn't see changes made "
                         f"to it. Left as is; to fix it, move it to the Trash and make the folder again.")
        else:
            link.symlink_to(target)
            lines.append(f"- {name}: added")
    for old, new in RETIRED.items():
        link = folder / old
        if link.is_symlink():
            link.unlink()
            lines.append(f"- {old}: removed (it's now called {new})")
        elif link.exists():
            lines.append(f"- {old}: a separate copy from an earlier version, left as is (the shortcut is "
                         f"now called {new}); you can move it to the Trash")
    return lines


def check() -> str:
    """One line for the status report."""
    folder = folder_path()
    if not folder.exists():
        return "not made yet (say \"make the Hermes folder\" or send /everyday folder)"
    broken = [name for name, target in shortcuts() if target.exists() and not _points_to(folder / name, target)]
    broken += [old for old in RETIRED if (folder / old).is_symlink()]
    return f'"{folder}", all shortcuts ok' if not broken else f'"{folder}", needs repair: {", ".join(broken)}'
