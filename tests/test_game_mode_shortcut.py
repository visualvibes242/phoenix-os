import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


class GamingModeShortcutTests(unittest.TestCase):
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
