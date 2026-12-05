import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


class GamingModeShortcutTests(unittest.TestCase):
    def test_application_shortcuts_are_registered_and_call_existing_actions(self):
        source = (Path(__file__).resolve().parents[1] /
                  "applications/phoenix-game-mode/main.py").read_text(encoding="utf-8")
        self.assertIn('("save-profile", "<Primary>s", self._shortcut_save_profile)', source)
        self.assertIn('("launch-game", "<Primary>Return", self._shortcut_launch_game)', source)
        self.assertIn('self.set_accels_for_action("app." + name, [accelerator])', source)
        self.assertIn('self._save_profile(None)', source)
        self.assertIn('self._launch_game(None)', source)
        self.assertIn('Ctrl+S · Enregistrer le profil', source)
        self.assertIn('Ctrl+Entrée · Lancer le jeu', source)

    def test_super_g_launches_phoenix_gaming_mode(self):
        config = (Path(__file__).resolve().parents[1] /
                  "build/live-image/config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml")
        root = ET.parse(config).getroot()
        self.assertEqual(root.attrib.get("name"), "xfce4-keyboard-shortcuts")
        bindings = {}
        for prop in root.findall(".//property"):
            if prop.attrib.get("type") == "string":
                bindings[prop.attrib.get("name")] = prop.attrib.get("value")
        self.assertEqual(
            bindings.get("<Super>g"),
            "python3 /usr/share/phoenix-game-mode/main.py")


if __name__ == "__main__":
    unittest.main()
