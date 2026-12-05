from pathlib import Path
import tempfile
import unittest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-code-mode"))

from tool_settings import ToolSettingsStore


class ToolSettingsStoreTests(unittest.TestCase):
    def test_settings_are_isolated_by_profile_and_tool(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ToolSettingsStore(Path(directory) / "settings.json")
            store.set("python", "vscode", "--new-window", directory)
            store.set("networking", "vscode", "--disable-extensions", "")
            self.assertEqual(store.get("python", "vscode")["arguments"], ["--new-window"])
            self.assertEqual(store.get("networking", "vscode")["arguments"], ["--disable-extensions"])
            self.assertEqual(store.get("python", "terminal")["arguments"], [])

    def test_empty_settings_remove_existing_override(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ToolSettingsStore(Path(directory) / "settings.json")
            store.set("python", "vscode", "--new-window", "")
            store.set("python", "vscode", "", "")
            self.assertEqual(store.get("python", "vscode"), {
                "arguments": [], "working_directory": ""
            })

    def test_rejects_shell_control_characters_and_bad_quotes(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ToolSettingsStore(Path(directory) / "settings.json")
            for arguments in ("--flag\nmalicious", "'unterminated"):
                with self.subTest(arguments=arguments):
                    with self.assertRaises(ValueError):
                        store.set("python", "vscode", arguments, "")

    def test_shell_metacharacters_remain_plain_arguments(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ToolSettingsStore(Path(directory) / "settings.json")
            store.set("python", "vscode", "--flag; rm -rf /", "")
            self.assertEqual(
                store.get("python", "vscode")["arguments"],
                ["--flag;", "rm", "-rf", "/"],
            )

    def test_rejects_too_many_or_long_arguments(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ToolSettingsStore(Path(directory) / "settings.json")
            with self.assertRaises(ValueError):
                store.set("python", "vscode", " ".join(f"--arg{i}" for i in range(11)), "")
            with self.assertRaises(ValueError):
                store.set("python", "vscode", "x" * 161, "")

    def test_working_directory_must_exist_and_be_absolute(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ToolSettingsStore(Path(directory) / "settings.json")
            with self.assertRaises(ValueError):
                store.set("python", "vscode", "", "relative/path")
            with self.assertRaises(ValueError):
                store.set("python", "vscode", "", str(Path(directory) / "missing"))

    def test_settings_file_is_private(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            store = ToolSettingsStore(path)
            store.set("python", "vscode", "--new-window", "")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
