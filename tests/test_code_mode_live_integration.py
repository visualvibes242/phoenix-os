import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "applications/phoenix-code-mode"
LIVE = ROOT / "build/live-image/config/includes.chroot/usr/share/phoenix-code-mode"
DESKTOP = ROOT / "build/live-image/config/includes.chroot/usr/share/applications/phoenix-code-mode.desktop"
SHORTCUTS = ROOT / "build/live-image/config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"


class CodeModeLiveIntegrationTests(unittest.TestCase):
    def test_all_runtime_modules_are_installed_and_synchronized(self):
        for name in ("main.py", "core.py", "custom_profiles.py", "history.py", "tool_settings.py"):
            with self.subTest(module=name):
                self.assertTrue((LIVE / name).is_file())
                self.assertEqual((SOURCE / name).read_text(encoding="utf-8"), (LIVE / name).read_text(encoding="utf-8"))

    def test_desktop_entry_and_shortcut_point_to_installed_module(self):
        self.assertTrue(DESKTOP.is_file())
        desktop = DESKTOP.read_text(encoding="utf-8")
        self.assertIn("Exec=python3 /usr/share/phoenix-code-mode/main.py", desktop)
        shortcuts = SHORTCUTS.read_text(encoding="utf-8")
        self.assertIn('&lt;Super&gt;c', shortcuts)
        self.assertIn("python3 /usr/share/phoenix-code-mode/main.py", shortcuts)


if __name__ == "__main__":
    unittest.main()
