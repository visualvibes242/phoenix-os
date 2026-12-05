import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "build/live-image/config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"
DESKTOP = ROOT / "build/live-image/config/includes.chroot/usr/share/applications/phoenix-game-mode.desktop"
CONTROL_CENTER = ROOT / "applications/phoenix-control-center/main.py"
LIVE_CONTROL_CENTER = ROOT / "build/live-image/config/includes.chroot/usr/share/phoenix-control-center/main.py"


class GamingModeTaskbarIntegrationTests(unittest.TestCase):
    def test_panel_launcher_is_registered_and_points_to_installed_desktop_entry(self):
        tree = ET.parse(PANEL)
        root = tree.getroot()
        plugins = root.find("./property[@name='plugins']")
        self.assertIsNotNone(plugins)
        launcher = plugins.find("./property[@name='plugin-6']")
        self.assertIsNotNone(launcher)
        self.assertEqual(launcher.attrib.get("value"), "launcher")
        items = launcher.find("./property[@name='items']")
        self.assertIsNotNone(items)
        self.assertEqual(
            [item.attrib.get("value") for item in items.findall("value")],
            ["phoenix-game-mode.desktop"],
        )
        self.assertTrue(DESKTOP.is_file())

    def test_quick_controls_reports_saved_state_and_opens_dashboard(self):
        source = CONTROL_CENTER.read_text(encoding="utf-8")
        self.assertIn("def _refresh_gaming_mode_status(self):", source)
        self.assertIn("gaming-mode-performance.json", source)
        self.assertIn('["python3", "/usr/share/phoenix-game-mode/main.py"]', source)
        self.assertIn("self._refresh_gaming_mode_status()", source)

    def test_gaming_mode_uses_native_headerbar_scroll_and_compact_metrics(self):
        source = (ROOT / "applications/phoenix-game-mode/main.py").read_text(encoding="utf-8")
        self.assertIn('header = Gtk.HeaderBar()', source)
        self.assertIn('header.set_title_widget(header_title)', source)
        self.assertIn('scroll = Gtk.ScrolledWindow()', source)
        self.assertIn('scroll.set_child(root)', source)
        self.assertIn('metric-card', source)
        self.assertIn('#15191F', source)
        self.assertIn('#202630', source)
        self.assertIn('#F08A36', source)

    def test_confirmation_dialogs_share_native_styling_and_explicit_cancel(self):
        source = (ROOT / "applications/phoenix-game-mode/main.py").read_text(encoding="utf-8")
        self.assertIn("def _present_confirmation(", source)
        self.assertIn('dialog.set_title("Phoenix OS · Confirmation")', source)
        self.assertIn('dialog.add_button("Annuler", Gtk.ResponseType.CANCEL)', source)
        self.assertIn('confirm.add_css_class("suggested-action")', source)
        self.assertIn("def _set_status(self, message, tone=", source)
        for tone in ("status-info", "status-success", "status-warning", "status-error"):
            self.assertIn(tone, source)

    def test_live_image_uses_same_control_center_source(self):
        self.assertEqual(
            CONTROL_CENTER.read_text(encoding="utf-8"),
            LIVE_CONTROL_CENTER.read_text(encoding="utf-8"),
        )


    def test_gaming_session_states_are_explicit_and_game_requires_process_confirmation(self):
        source = (ROOT / "applications/phoenix-game-mode/main.py").read_text(encoding="utf-8")
        for state in ("inactive", "preparing", "running", "closing", "finished"):
            self.assertIn('"{}":'.format(state), source)
        self.assertIn('self._set_session_state("running", "Jeu confirmé dans l’arbre de processus Phoenix : " + names)', source)
        self.assertIn('self._set_session_state("running", "Processus de jeu correspondant détecté après le lancement Steam : "', source)
        self.assertIn('self._set_session_state("preparing", "Lanceur actif ; aucun processus de jeu confirmé.")', source)
        self.assertIn('self._set_session_state("closing"', source)
        self.assertIn('if self.session_profile == "steam" and not self.steam_game_seen:', source)
        self.assertIn('Steam a été ouvert ; attente d’un processus de jeu correspondant (90 s).', source)
        self.assertIn('self._set_session_state("finished"', source)

    def test_live_gaming_mode_source_matches_application_source(self):
        source = ROOT / "applications/phoenix-game-mode/main.py"
        live = ROOT / "build/live-image/config/includes.chroot/usr/share/phoenix-game-mode/main.py"
        self.assertEqual(source.read_text(encoding="utf-8"), live.read_text(encoding="utf-8"))


    def test_stop_launcher_is_limited_to_verified_non_steam_launcher(self):
        source = (ROOT / "applications/phoenix-game-mode/main.py").read_text(encoding="utf-8")
        self.assertIn('Gtk.Button(label="Arrêter le lanceur…")', source)
        self.assertIn('self.session_profile != "steam"', source)
        self.assertIn('self.session_profile == "steam"', source)
        self.assertIn('core.terminate_process_if_identity(pid, starttime)', source)
        self.assertIn('self._present_confirmation(', source)
        self.assertIn('Si la commande lancée est directement le jeu, celui-ci sera arrêté.', source)
        self.assertIn('Les processus enfants ne seront pas ciblés.', source)
        self.assertIn('self._update_stop_launcher_sensitivity()', source)


if __name__ == "__main__":
    unittest.main()
