from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-code-mode"))

from history import ProjectHistory


class ProjectHistoryTests(unittest.TestCase):
    def test_record_moves_project_to_front_and_preserves_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first, second = root / "first", root / "second"
            first.mkdir()
            second.mkdir()
            history = ProjectHistory(root / "state" / "history.json")
            history.record(first, "python")
            history.record(second, "networking")
            history.record(first)
            entries = history.list_projects()
            self.assertEqual([item["path"] for item in entries], [str(first), str(second)])
            self.assertEqual(entries[0]["workspace_id"], "python")

    def test_history_is_limited_to_fifteen_projects(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            history = ProjectHistory(root / "history.json")
            folders = []
            for index in range(18):
                folder = root / f"project-{index}"
                folder.mkdir()
                folders.append(folder)
                history.record(folder)
            self.assertEqual(len(history.list_projects()), 15)
            self.assertEqual(history.list_projects()[0]["path"], str(folders[-1]))

    def test_exclusion_removes_folder_and_hides_descendants(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            parent = root / "private"
            child = parent / "project"
            child.mkdir(parents=True)
            history = ProjectHistory(root / "history.json")
            history.record(child)
            history.exclude(parent)
            self.assertEqual(history.list_projects(), ())
            self.assertEqual(history.list_exclusions(), (str(parent),))

    def test_unexclude_allows_recording_again(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "project"
            folder.mkdir()
            history = ProjectHistory(root / "history.json")
            history.exclude(folder)
            history.record(folder)
            self.assertEqual(history.list_projects(), ())
            history.unexclude(folder)
            history.record(folder, "general-dev")
            self.assertEqual(history.list_projects()[0]["workspace_id"], "general-dev")

    def test_remove_deletes_only_selected_history_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()
            history = ProjectHistory(root / "history.json")
            history.record(a)
            history.record(b)
            history.remove(a)
            self.assertEqual([item["path"] for item in history.list_projects()], [str(b)])

    def test_missing_projects_are_not_returned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "project"
            folder.mkdir()
            history = ProjectHistory(root / "history.json")
            history.record(folder)
            folder.rmdir()
            self.assertEqual(history.list_projects(), ())

    def test_corrupt_file_is_preserved_and_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            file_path = Path(directory) / "history.json"
            file_path.write_text("{broken", encoding="utf-8")
            history = ProjectHistory(file_path)
            with self.assertRaises(ValueError):
                history.list_projects()
            with self.assertRaises(ValueError):
                history.record(directory)
            self.assertEqual(file_path.read_text(encoding="utf-8"), "{broken")

    def test_history_file_is_private(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "project"
            folder.mkdir()
            history = ProjectHistory(root / "state" / "history.json")
            history.record(folder)
            self.assertEqual(history.file_path.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
