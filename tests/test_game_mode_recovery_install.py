"""Packaging checks for the login-time Gaming Mode recovery helper."""
import configparser
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "applications" / "phoenix-game-mode"
LIVE = ROOT / "build" / "live-image" / "config" / "includes.chroot"
INSTALLED = LIVE / "usr" / "share" / "phoenix-game-mode"


class GamingModeRecoveryInstallTests(unittest.TestCase):
    def test_live_helper_and_runtime_modules_match_application_sources(self):
        for name in ("core.py", "main.py", "performance-recovery.py"):
            with self.subTest(name=name):
                self.assertEqual(
                    (SOURCE / name).read_bytes(),
                    (INSTALLED / name).read_bytes(),
                )

    def test_login_autostart_invokes_installed_helper_without_terminal(self):
        desktop_file = (
            LIVE / "etc" / "xdg" / "autostart"
            / "phoenix-performance-recovery.desktop"
        )
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(desktop_file, encoding="utf-8")
        entry = parser["Desktop Entry"]
        self.assertEqual(entry["Type"], "Application")
        self.assertEqual(
            entry["Exec"],
            "/usr/bin/python3 /usr/share/phoenix-game-mode/performance-recovery.py",
        )
        self.assertEqual(entry["NoDisplay"].lower(), "true")
        self.assertEqual(entry["Terminal"].lower(), "false")
        self.assertEqual(entry["X-GNOME-Autostart-enabled"].lower(), "true")

    def test_gtk4_runtime_is_included_in_live_desktop_packages(self):
        package_list = (
            ROOT / "build" / "live-image" / "config" / "package-lists"
            / "phoenix-desktop.list.chroot"
        ).read_text(encoding="utf-8")
        self.assertIn("python3-gi", package_list)
        self.assertIn("gir1.2-gtk-4.0", package_list)


if __name__ == "__main__":
    unittest.main()
