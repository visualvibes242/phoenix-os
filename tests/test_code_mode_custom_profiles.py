from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-code-mode"))

from core import WorkspaceSpec, DEFAULT_TOOLS
from custom_profiles import CustomWorkspaceStore
from tool_settings import ToolSettingsStore


class CustomWorkspaceStoreTests(unittest.TestCase):
    def test_save_and_reload_custom_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CustomWorkspaceStore(Path(directory) / "config" / "profiles.json")
            profile = WorkspaceSpec("my-python", "Mon Python", "Mes outils Python", ("python", "git"))
            store.save_profile(profile, {item.tool_id for item in DEFAULT_TOOLS})
            self.assertEqual(store.list_profiles(), (profile,))

    def test_rejects_duplicate_and_default_like_invalid_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CustomWorkspaceStore(Path(directory) / "profiles.json")
            valid = {item.tool_id for item in DEFAULT_TOOLS}
            profile = WorkspaceSpec("my-profile", "Profil", "Description", ("git",))
            store.save_profile(profile, valid)
            with self.assertRaises(ValueError):
                store.save_profile(profile, valid)
            with self.assertRaises(ValueError):
                WorkspaceSpec("Bad ID", "Profil", "Description", ("git",))

    def test_cannot_override_builtin_profile_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CustomWorkspaceStore(Path(directory) / "profiles.json")
            profile = WorkspaceSpec("python", "Autre Python", "Description", ("python",))
            with self.assertRaises(ValueError):
                store.save_profile(profile, {item.tool_id for item in DEFAULT_TOOLS})

    def test_rejects_unknown_tools(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CustomWorkspaceStore(Path(directory) / "profiles.json")
            profile = WorkspaceSpec("my-profile", "Profil", "Description", ("not-a-tool",))
            with self.assertRaises(ValueError):
                store.save_profile(profile, {item.tool_id for item in DEFAULT_TOOLS})

    def test_update_custom_profile_keeps_identifier_and_changes_tools(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CustomWorkspaceStore(Path(directory) / "profiles.json")
            valid = {item.tool_id for item in DEFAULT_TOOLS}
            original = WorkspaceSpec("my-profile", "Profil", "Description", ("git",))
            updated = WorkspaceSpec("my-profile", "Profil réseau", "Outils réseau", ("ssh", "wireshark"))
            store.save_profile(original, valid)
            store.update_profile(updated, valid)
            self.assertEqual(store.list_profiles(), (updated,))

    def test_remove_custom_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CustomWorkspaceStore(Path(directory) / "profiles.json")
            profile = WorkspaceSpec("my-profile", "Profil", "Description", ("git",))
            store.save_profile(profile, {item.tool_id for item in DEFAULT_TOOLS})
            store.remove_profile("my-profile")
            self.assertEqual(store.list_profiles(), ())

    def test_export_then_import_profiles(self):
        with tempfile.TemporaryDirectory() as directory:
            valid = {item.tool_id for item in DEFAULT_TOOLS}
            source = CustomWorkspaceStore(Path(directory) / "source.json")
            target = CustomWorkspaceStore(Path(directory) / "target.json")
            profile = WorkspaceSpec("network-lab", "Labo réseau", "Cisco et GNS3", ("ssh", "wireshark"))
            source.save_profile(profile, valid)
            export_path = Path(directory) / "export" / "phoenix.json"
            self.assertEqual(source.export_profiles(export_path), 1)
            self.assertEqual(target.import_profiles(export_path, valid), 1)
            self.assertEqual(target.list_profiles(), (profile,))
            self.assertEqual(export_path.stat().st_mode & 0o777, 0o600)

    def test_export_import_preserves_profile_tool_preferences(self):
        with tempfile.TemporaryDirectory() as directory:
            valid = {item.tool_id for item in DEFAULT_TOOLS}
            source_profiles = CustomWorkspaceStore(Path(directory) / "source-profiles.json")
            target_profiles = CustomWorkspaceStore(Path(directory) / "target-profiles.json")
            source_settings = ToolSettingsStore(Path(directory) / "source-settings.json")
            target_settings = ToolSettingsStore(Path(directory) / "target-settings.json")
            profile = WorkspaceSpec("web-work", "Web", "Projet web", ("vscode", "node"))
            source_profiles.save_profile(profile, valid)
            source_settings.set("web-work", "vscode", "--new-window", directory)
            bundle = Path(directory) / "phoenix-export.json"
            source_profiles.export_profiles(bundle, source_settings)
            count = target_profiles.import_profiles(bundle, valid, target_settings)
            self.assertEqual(count, 1)
            self.assertEqual(target_profiles.list_profiles(), (profile,))
            self.assertEqual(
                target_settings.get("web-work", "vscode")["arguments"],
                ["--new-window"],
            )
            self.assertEqual(
                target_settings.get("web-work", "vscode")["working_directory"],
                str(Path(directory).resolve()),
            )

    def test_import_bundle_rolls_back_profiles_when_settings_conflict(self):
        with tempfile.TemporaryDirectory() as directory:
            valid = {item.tool_id for item in DEFAULT_TOOLS}
            source_profiles = CustomWorkspaceStore(Path(directory) / "source-profiles.json")
            target_profiles = CustomWorkspaceStore(Path(directory) / "target-profiles.json")
            source_settings = ToolSettingsStore(Path(directory) / "source-settings.json")
            target_settings = ToolSettingsStore(Path(directory) / "target-settings.json")
            profile = WorkspaceSpec("portable-work", "Portable", "Test", ("vscode",))
            source_profiles.save_profile(profile, valid)
            source_settings.set("portable-work", "vscode", "--new-window", "")
            target_settings.set("portable-work", "vscode", "--reuse-window", "")
            bundle = Path(directory) / "phoenix-export.json"
            source_profiles.export_profiles(bundle, source_settings)
            with self.assertRaises(ValueError):
                target_profiles.import_profiles(bundle, valid, target_settings)
            self.assertEqual(target_profiles.list_profiles(), ())

    def test_import_conflict_is_all_or_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            valid = {item.tool_id for item in DEFAULT_TOOLS}
            store = CustomWorkspaceStore(Path(directory) / "local.json")
            existing = WorkspaceSpec("already-here", "Local", "Profil local", ("git",))
            store.save_profile(existing, valid)
            incoming = CustomWorkspaceStore(Path(directory) / "incoming.json")
            incoming.save_profile(WorkspaceSpec("new-one", "Nouveau", "À importer", ("python",)), valid)
            incoming.save_profile(WorkspaceSpec("already-here", "Collision", "Conflit", ("git",)), valid)
            export_path = Path(directory) / "incoming-export.json"
            incoming.export_profiles(export_path)
            with self.assertRaises(ValueError):
                store.import_profiles(export_path, valid)
            self.assertEqual(store.list_profiles(), (existing,))

    def test_import_rejects_unknown_tools_without_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "incoming.json"
            path.write_text('{"version": 1, "profiles": [{"workspace_id": "my-profile", "name": "Profil", "description": "Test", "tool_ids": ["missing-tool"]}]}', encoding="utf-8")
            store = CustomWorkspaceStore(Path(directory) / "local.json")
            with self.assertRaises(ValueError):
                store.import_profiles(path, {item.tool_id for item in DEFAULT_TOOLS})
            self.assertEqual(store.list_profiles(), ())

    def test_import_rejects_reserved_builtin_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "incoming.json"
            path.write_text('{"version": 1, "profiles": [{"workspace_id": "python", "name": "Python", "description": "Test", "tool_ids": ["python"]}]}', encoding="utf-8")
            store = CustomWorkspaceStore(Path(directory) / "local.json")
            with self.assertRaises(ValueError):
                store.preview_import(path, {item.tool_id for item in DEFAULT_TOOLS})

    def test_corrupt_file_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profiles.json"
            path.write_text("{bad", encoding="utf-8")
            store = CustomWorkspaceStore(path)
            with self.assertRaises(ValueError):
                store.list_profiles()
            self.assertEqual(path.read_text(encoding="utf-8"), "{bad")

    def test_profile_file_permissions_are_private(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profiles.json"
            store = CustomWorkspaceStore(path)
            profile = WorkspaceSpec("my-profile", "Profil", "Description", ("git",))
            store.save_profile(profile, {item.tool_id for item in DEFAULT_TOOLS})
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
