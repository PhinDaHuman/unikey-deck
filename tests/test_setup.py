import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from unikey_deck import setup


class SetupTest(unittest.TestCase):
    """Runs against a fake system; no real commands are executed."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "state" / "state.json"
        self.profile = Path(tmp.name) / "fcitx5" / "profile"
        self.apps = set()
        self.keyboard = "old.desktop"
        self.launcher = f"/exports/{setup.FCITX}.desktop"
        self.fail_install = False
        fakes = {
            "state_file": lambda: self.state,
            "profile_file": lambda: self.profile,
            "installed": lambda p: p in self.apps,
            "ibus_running": lambda: False,
            "keyboard_setting": lambda: self.keyboard,
            "set_keyboard": lambda v: setattr(self, "keyboard", v),
            "find_launcher": lambda: self.launcher,
            "run": self.fake_run,
        }
        for name, fake in fakes.items():
            patcher = patch.object(setup, name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        out = redirect_stdout(StringIO())
        out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)

    def fake_run(self, *cmd, check=True):
        packages = {c for c in cmd if c in setup.PACKAGES}
        if cmd[:2] == ("flatpak", "install"):
            if self.fail_install:
                raise setup.SetupError("offline")
            self.apps |= packages
        elif cmd[:2] == ("flatpak", "uninstall"):
            self.apps -= packages
        return ""

    def test_round_trip_restores_everything(self):
        setup.install()
        self.assertEqual(self.apps, set(setup.PACKAGES))
        self.assertEqual(self.keyboard, self.launcher)
        setup.uninstall()
        self.assertEqual(self.apps, set())
        self.assertEqual(self.keyboard, "old.desktop")
        self.assertFalse(self.state.exists())

    def test_second_install_keeps_original_state(self):
        setup.install()
        setup.install()
        self.assertEqual(json.loads(self.state.read_text())["keyboard"], "old.desktop")

    def test_preexisting_fcitx_is_kept(self):
        self.apps.add(setup.FCITX)
        setup.install()
        setup.uninstall()
        self.assertEqual(self.apps, {setup.FCITX})

    def test_failed_download_leaves_keyboard_alone(self):
        self.fail_install = True
        with self.assertRaises(setup.SetupError):
            setup.install()
        self.assertEqual(self.keyboard, "old.desktop")

    def test_later_keyboard_choice_is_kept(self):
        setup.install()
        self.keyboard = "maliit.desktop"
        setup.uninstall()
        self.assertEqual(self.keyboard, "maliit.desktop")

    def test_unikey_is_added(self):
        setup.install()
        self.assertIn("Name=unikey", self.profile.read_text())

    def test_existing_profile_is_kept(self):
        self.profile.parent.mkdir()
        self.profile.write_text("mine")
        setup.install()
        self.assertEqual(self.profile.read_text(), "mine")

    def test_uninstall_without_state(self):
        with self.assertRaises(setup.SetupError):
            setup.uninstall()


class LauncherTest(unittest.TestCase):
    def test_only_virtual_keyboard_launcher_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            plain = folder / f"{setup.FCITX}.desktop"
            plain.write_text("[Desktop Entry]\n")
            self.assertIsNone(setup.find_launcher(folder))
            plain.write_text("[Desktop Entry]\nX-KDE-Wayland-VirtualKeyboard=true\n")
            self.assertEqual(setup.find_launcher(folder), str(plain))


if __name__ == "__main__":
    unittest.main()
