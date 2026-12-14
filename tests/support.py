"""Shared helpers for the tests.

Run the tests with Hermes's own Python (the one Hermes runs with), from the plugin's folder:

    <hermes python> -m unittest discover -s tests -t .

Every test works in a throwaway Hermes home and a throwaway user home, so nothing on the
computer running the tests is read or changed.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]
MODULE = "everyday_pack_under_test"


def load_pack():
    """Import the pack fresh (module state such as step counters starts empty)."""
    for name in [n for n in sys.modules if n == MODULE or n.startswith(MODULE + ".")]:
        del sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        MODULE, PACK_ROOT / "__init__.py", submodule_search_locations=[str(PACK_ROOT)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[MODULE] = module
    spec.loader.exec_module(module)
    return module


def submodule(name: str):
    return importlib.import_module(f"{MODULE}.{name}")


class TempHomes(unittest.TestCase):
    """Each test gets its own Hermes home (HERMES_HOME) and user home (HOME)."""

    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="everyday-test-")
        self.hermes_home = Path(self._tmp) / "hermes"
        self.user_home = Path(self._tmp) / "user"
        self.hermes_home.mkdir()
        self.user_home.mkdir()
        self._saved_env = {k: os.environ.get(k) for k in ("HERMES_HOME", "HOME", "HERMES_REAL_HOME")}
        os.environ["HERMES_HOME"] = str(self.hermes_home)
        os.environ["HOME"] = str(self.user_home)
        os.environ["HERMES_REAL_HOME"] = str(self.user_home)
        self.pack = load_pack()

    def tearDown(self):
        for key, value in self._saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        _remove_tree(self._tmp)

    def write_config(self, text: str) -> Path:
        path = self.hermes_home / "config.yaml"
        path.write_text(text, encoding="utf-8")
        return path


def _remove_tree(path: str) -> None:
    """Remove a throwaway folder, including read-only files some tools leave behind."""
    import stat

    def retry_writable(func, target, _exc):
        try:
            os.chmod(target, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
            func(target)
        except OSError:
            pass

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry_writable)
    else:
        shutil.rmtree(path, onerror=retry_writable)


def hermes_available() -> bool:
    import importlib.util
    try:
        return importlib.util.find_spec("hermes_cli.config") is not None
    except (ImportError, ValueError):
        return False


needs_hermes = unittest.skipUnless(hermes_available(), "needs Hermes's own Python (hermes_cli not importable)")
