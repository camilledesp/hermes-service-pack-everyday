"""The visible Hermes folder of shortcuts."""
from __future__ import annotations

import os
import unittest
from pathlib import Path

from tests.support import TempHomes, submodule


class Folder(TempHomes):
    def setUp(self):
        super().setUp()
        memories = self.hermes_home / "memories"
        memories.mkdir()
        (memories / "USER.md").write_text("About: test person")
        (memories / "MEMORY.md").write_text("")
        (self.hermes_home / "SOUL.md").write_text("You are Hermes.")
        self.folder = submodule("folder")
        self.target = self.user_home / "Hermes"

    def test_creates_all_shortcuts(self):
        report = "\n".join(self.folder.make_or_repair())
        self.assertIn("made just now", report)
        names = sorted(p.name for p in self.target.iterdir())
        self.assertEqual(names, sorted(name for name, _t in self.folder.shortcuts()))
        for name, real in self.folder.shortcuts():
            self.assertTrue((self.target / name).is_symlink(), name)
            self.assertEqual(Path(os.readlink(self.target / name)), real)
        self.assertEqual((self.target / "My profile.md").read_text(), "About: test person")
        self.assertIn("all shortcuts ok", self.folder.check())

    def test_running_again_is_safe(self):
        self.folder.make_or_repair()
        report = self.folder.make_or_repair()
        self.assertTrue(all(line.endswith(": ok") for line in report[1:]), report)

    def test_repairs_a_wrong_shortcut(self):
        self.folder.make_or_repair()
        (self.target / "My profile.md").unlink()
        (self.target / "My profile.md").symlink_to(self.hermes_home / "SOUL.md")
        self.assertIn("needs repair", self.folder.check())
        report = "\n".join(self.folder.make_or_repair())
        self.assertIn("My profile.md: repaired", report)
        self.assertEqual((self.target / "My profile.md").read_text(), "About: test person")

    def test_never_overwrites_a_real_file(self):
        self.folder.make_or_repair()
        (self.target / "My profile.md").unlink()
        (self.target / "My profile.md").write_text("a copy someone saved")
        report = "\n".join(self.folder.make_or_repair())
        self.assertIn("is a separate copy", report)
        self.assertEqual((self.target / "My profile.md").read_text(), "a copy someone saved")

    def test_old_shortcut_names_are_replaced(self):
        self.target.mkdir()
        (self.target / "About me.md").symlink_to(self.hermes_home / "memories" / "USER.md")
        self.assertIn("needs repair", self.folder.check())
        report = "\n".join(self.folder.make_or_repair())
        self.assertIn("About me.md: removed (it's now called My profile.md)", report)
        self.assertFalse((self.target / "About me.md").exists())
        self.assertTrue((self.target / "My profile.md").is_symlink())
        self.assertIn("all shortcuts ok", self.folder.check())

    def test_an_old_name_that_is_a_real_file_is_kept(self):
        self.target.mkdir()
        (self.target / "About me.md").write_text("someone's own copy")
        report = "\n".join(self.folder.make_or_repair())
        self.assertIn("About me.md: a separate copy", report)
        self.assertEqual((self.target / "About me.md").read_text(), "someone's own copy")

    def test_each_assistant_gets_its_own_folder(self):
        import os
        root = self.user_home / ".hermes"
        other = root / "profiles" / "coder"
        (other / "memories").mkdir(parents=True)
        (other / "memories" / "USER.md").write_text("About: test person")
        os.environ["HERMES_HOME"] = str(other)
        self.assertEqual(self.folder.folder_path(), self.user_home / "Hermes (coder)")
        # The report quotes the whole name, so "(coder)" can't be read as a remark and dropped.
        report = self.folder.make_or_repair()[0]
        self.assertIn(f'"{self.user_home / "Hermes (coder)"}"', report)
        os.environ["HERMES_HOME"] = str(root)
        self.assertEqual(self.folder.folder_path(), self.user_home / "Hermes")

    def test_skips_files_that_dont_exist_yet(self):
        (self.hermes_home / "SOUL.md").unlink()
        report = "\n".join(self.folder.make_or_repair())
        self.assertIn("Hermes personality.md: skipped", report)


if __name__ == "__main__":
    unittest.main()
