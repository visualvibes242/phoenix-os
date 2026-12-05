import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-game-mode"))
import core


class GamingModeCoreTests(unittest.TestCase):
    def test_default_profiles_are_present(self):
        self.assertEqual([p["id"] for p in core.default_config()["profiles"]], list(core.PROFILE_IDS))

    def test_config_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            data = core.default_config()
            data["profiles"][0]["command"] = "steam --bigpicture"
            core.save_config(path, data)
            self.assertEqual(core.load_config(path)["profiles"][0]["command"], "steam --bigpicture")

    def test_missing_config_uses_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(core.load_config(Path(directory) / "missing.json"), core.default_config())

    def test_corrupt_config_uses_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{", encoding="utf-8")
            self.assertEqual(core.load_config(path), core.default_config())

    def test_invalid_profile_set_rejected(self):
        data = core.default_config()
        data["profiles"].pop()
        with self.assertRaises(ValueError):
            core.validate_config(data)

    def test_duplicate_profile_rejected(self):
        data = core.default_config()
        data["profiles"][1]["id"] = "steam"
        with self.assertRaises(ValueError):
            core.validate_config(data)

    def test_command_parsing_preserves_arguments(self):
        self.assertEqual(
            core.parse_command('"/opt/My Game/game" --fullscreen'),
            ["/opt/My Game/game", "--fullscreen"])

    def test_shell_metacharacters_are_not_interpreted(self):
        self.assertEqual(
            core.parse_command("game; touch /tmp/pwned"),
            ["game;", "touch", "/tmp/pwned"])

    def test_empty_command_rejected(self):
        with self.assertRaises(ValueError):
            core.parse_command("   ")

    def test_missing_executable_rejected(self):
        with self.assertRaises(ValueError):
            core.build_launch_argv("phoenix-nonexistent-command", which=lambda _name: None)

    def test_optional_wrappers_are_applied(self):
        mapping = {
            "game": "/usr/bin/game",
            "gamemoderun": "/usr/bin/gamemoderun",
            "mangohud": "/usr/bin/mangohud",
        }
        argv = core.build_launch_argv("game --arg", True, True, which=mapping.get)
        self.assertEqual(argv, [
            "/usr/bin/gamemoderun", "/usr/bin/mangohud", "/usr/bin/game", "--arg"])

    def test_missing_optional_wrapper_is_reported(self):
        with self.assertRaises(ValueError):
            core.build_launch_argv("game", True, False, which=lambda _name: None)

    def test_config_path_respects_xdg(self):
        self.assertEqual(
            core.config_path_from_env({"XDG_CONFIG_HOME": "/tmp/config"}),
            "/tmp/config/phoenix-os/gaming-mode.json")


if __name__ == "__main__":
    unittest.main()
