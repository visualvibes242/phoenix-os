from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-code-mode"))

from core import WorkspaceSpec, DEFAULT_TOOLS
from custom_profiles import CustomWorkspaceStore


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
