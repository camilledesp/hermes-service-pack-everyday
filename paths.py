"""Where the Everyday Service Pack keeps things.

Three places, on purpose:

- This plugin's own folder (``PLUGIN``): the code, the texts Hermes reads, the skills and the
  docs. It comes from the GitHub repository and is replaced by updates (``hermes plugins
  update`` sets local edits aside and puts them back on top).
- The pack's data folder (``DATA``), inside Hermes's ``plugin-data`` folder: what the pack
  records while it runs (the setup record and settings backups, the night review's bookmark
  and the nightly backups of the memory notes, whether the setup was offered).
- Hermes's own folders, only where Hermes requires it: the two night-review scripts are copied
  into ``scripts/`` because Hermes only runs routine scripts from there.

Nothing here reads Hermes's chat database; only the night-review scripts do, read-only.
"""
from __future__ import annotations

import os
from pathlib import Path

PLUGIN_NAME = "service-pack-everyday"   # the name in plugin.yaml; also the skills' prefix
PLUGIN = Path(__file__).resolve().parent
TEXTS = PLUGIN / "texts"
SKILLS = PLUGIN / "skills"
SHIPPED_SCRIPTS = PLUGIN / "scripts"


def hermes_home() -> Path:
    """Hermes's home folder for the running profile (``~/.hermes`` unless HERMES_HOME says otherwise)."""
    try:
        from hermes_constants import get_hermes_home
        return Path(get_hermes_home())
    except Exception:
        return Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes").expanduser()


def data_dir() -> Path:
    """The pack's data folder (made if missing). A fixed, readable name, so the night-review
    scripts, which run outside the plugin, find the same folder."""
    path = hermes_home() / "plugin-data" / PLUGIN_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def scripts_dir() -> Path:
    return hermes_home() / "scripts"


def memories_dir() -> Path:
    return hermes_home() / "memories"


# Files in the data folder
SETUP_RECORD = "setup.json"            # what setup changed, so undo can put it back
SETTINGS_BACKUPS = "settings-backups"  # a copy of config.yaml before each setup or undo
ONBOARDING_RECORD = "onboarding.json"  # when the setup chat was offered
NIGHT_STATE = "memory-night-state.json"
MEMORY_BACKUPS = "memory-backups"

# Before it was a plugin, an early version of the pack kept its records in ~/.hermes/service-pack/.
# Setup carries them over (pack_setup._migrate_legacy), and the setup-chat offer checks its old
# record there so it isn't offered twice. Nothing else reads that folder.
LEGACY_PACK = "service-pack"


def read_text(name: str, limit: int = 4000) -> str:
    """A text from texts/, or "" if it's missing. Hermes caps plugin prompt sections at 4,000 characters."""
    try:
        return (TEXTS / name).read_text(encoding="utf-8")[:limit]
    except OSError:
        return ""
