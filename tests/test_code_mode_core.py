"""Unit tests for the dependency-free Phoenix Code Mode core."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-code-mode")
)

from core import (
    ToolCatalog,
    ToolSpec,
    WorkspaceCatalog,
    WorkspaceSpec,
    analyze_project_directory,
    inspect_project_environment,
    build_preparation_actions,
    start_preparation,
    build_launch_command,
    launch_tool,
    validate_project_directory,
)


class ToolCatalogTests(unittest.TestCase):
    def test_default_catalogue_has_unique_tool_ids(self):
        catalog = ToolCatalog()
        ids = [tool.tool_id for tool in catalog.list_tools()]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("gns3", ids)
        self.assertIn("packet-tracer", ids)

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(ValueError):
            ToolCatalog().get("not-a-tool")

    def test_duplicate_ids_are_rejected(self):
        spec = ToolSpec("git", "Git", "dev", "git", "Git")
        with self.assertRaises(ValueError):
            ToolCatalog((spec, spec))

    def test_detection_reports_missing_tool_without_failing_catalogue(self):
        catalog = ToolCatalog((ToolSpec("editor", "Editor", "editor", "not-installed", "Test"),))
        with patch("core.shutil.which", return_value=None):
            status = catalog.detect("editor")
        self.assertFalse(status.available)
        self.assertIsNone(status.resolved_executable)


class ProjectPathTests(unittest.TestCase):
    def test_resolves_existing_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(validate_project_directory(directory), Path(directory).resolve())

    def test_rejects_missing_directory(self):
        with self.assertRaises(ValueError):
            validate_project_directory("/path/that/does/not/exist/phoenix")

    def test_rejects_file_as_project(self):
        with tempfile.NamedTemporaryFile() as file_handle:
            with self.assertRaises(ValueError):
                validate_project_directory(file_handle.name)

    def test_rejects_empty_path(self):
        with self.assertRaises(ValueError):
            validate_project_directory("")


class LaunchPreparationTests(unittest.TestCase):
    def test_editor_receives_project_as_separate_argument(self):
        spec = ToolSpec("editor", "Editor", "editor", "editor", "Test", True)
        with tempfile.TemporaryDirectory() as directory:
            argv, cwd = build_launch_command(spec, "/usr/bin/editor", directory)
        self.assertEqual(argv, ["/usr/bin/editor", str(Path(directory).resolve())])
        self.assertIsNone(cwd)

    def test_terminal_uses_project_as_working_directory(self):
        spec = ToolSpec("terminal", "Terminal", "terminal", "terminal", "Test", uses_project_as_cwd=True)
        with tempfile.TemporaryDirectory() as directory:
            argv, cwd = build_launch_command(spec, "/usr/bin/terminal", directory)
        self.assertEqual(argv, ["/usr/bin/terminal"])
        self.assertEqual(cwd, Path(directory).resolve())

    def test_invalid_project_is_rejected_before_launch(self):
        spec = ToolSpec("editor", "Editor", "editor", "editor", "Test", True)
        with self.assertRaises(ValueError):
            build_launch_command(spec, "/usr/bin/editor", "/missing/phoenix-project")

    def test_launch_applies_extra_arguments_and_custom_working_directory(self):
        spec = ToolSpec("editor", "Editor", "editor", "editor", "Test", True)
        with tempfile.TemporaryDirectory() as project, tempfile.TemporaryDirectory() as custom:
            argv, cwd = build_launch_command(
                spec, "/usr/bin/editor", project,
                ("--new-window", "--reuse-window"), custom,
            )
        self.assertEqual(argv, [
            "/usr/bin/editor", "--new-window", "--reuse-window",
            str(Path(project).resolve()),
        ])
        self.assertEqual(cwd, Path(custom).resolve())

    def test_launch_rejects_invalid_extra_arguments(self):
        spec = ToolSpec("editor", "Editor", "editor", "editor", "Test")
        with self.assertRaises(ValueError):
            build_launch_command(spec, "/usr/bin/editor", extra_arguments=("--bad\\x00arg",))

    def test_launch_uses_argument_list_and_disables_shell(self):
        spec = ToolSpec("editor", "Editor", "editor", "editor", "Test", True)
        with tempfile.TemporaryDirectory() as directory:
            with patch("core.shutil.which", return_value="/usr/bin/editor"):
                popen = unittest.mock.Mock(return_value="process")
                process = launch_tool(spec, directory, popen=popen)
        self.assertEqual(process, "process")
        args, kwargs = popen.call_args
        self.assertEqual(args[0], ["/usr/bin/editor", str(Path(directory).resolve())])
        self.assertIs(kwargs["shell"], False)
        self.assertIs(kwargs["close_fds"], True)

    def test_missing_executable_never_invokes_process_launcher(self):
        spec = ToolSpec("editor", "Editor", "editor", "missing-editor", "Test")
        popen = unittest.mock.Mock()
        with patch("core.shutil.which", return_value=None):
            with self.assertRaises(FileNotFoundError):
                launch_tool(spec, popen=popen)
        popen.assert_not_called()


class WorkspaceCatalogTests(unittest.TestCase):
    def test_default_profiles_cover_the_expected_activities(self):
        catalog = WorkspaceCatalog()
        ids = [workspace.workspace_id for workspace in catalog.list_workspaces()]
        self.assertEqual(
            ids,
            ["general-dev", "python", "web-node", "networking", "gns3-lab", "3d-creation"],
        )

    def test_profile_inspection_reports_only_its_declared_tools(self):
        tools = ToolCatalog((
            ToolSpec("editor", "Editor", "editor", "editor", "Test"),
            ToolSpec("python", "Python", "language", "python3", "Test"),
        ))
        profiles = (WorkspaceSpec("python", "Python", "Python work", ("editor", "python")),)
        catalog = WorkspaceCatalog(tools, profiles)
        with patch("core.shutil.which", side_effect=["/usr/bin/editor", None]):
            result = catalog.inspect("python")
        self.assertEqual([item.spec.tool_id for item in result], ["editor", "python"])
        self.assertTrue(result[0].available)
        self.assertFalse(result[1].available)

    def test_unknown_tool_in_profile_is_rejected(self):
        profile = WorkspaceSpec("broken", "Broken", "Invalid profile", ("missing",))
        with self.assertRaises(ValueError):
            WorkspaceCatalog(ToolCatalog(), (profile,))

    def test_duplicate_workspace_ids_are_rejected(self):
        profile = WorkspaceSpec("python", "Python", "Python work", ("python",))
        with self.assertRaises(ValueError):
            WorkspaceCatalog(ToolCatalog(), (profile, profile))

    def test_unknown_workspace_is_rejected(self):
        with self.assertRaises(ValueError):
            WorkspaceCatalog().get("unknown")

    def test_workspace_requires_unique_tools(self):
        with self.assertRaises(ValueError):
            WorkspaceSpec("python", "Python", "Python work", ("python", "python"))


class ProjectAnalysisTests(unittest.TestCase):
    def test_detects_python_web_and_git_markers_without_reading_contents(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "pyproject.toml").write_text("secret = 'do not inspect'", encoding="utf-8")
            (root / "package.json").write_text("{ invalid json", encoding="utf-8")
            (root / ".git").mkdir()
            result = analyze_project_directory(root)
        self.assertEqual(result.project_types, ("Python", "Web / Node.js", "Git"))
        self.assertIn("python", result.suggested_tool_ids)
        self.assertIn("node", result.suggested_tool_ids)
        self.assertIn("git", result.suggested_tool_ids)
        self.assertTrue(any("n'ont pas été lus" in note for note in result.notes))

    def test_detects_gns3_and_blender_by_extension(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "campus-lab.gns3").touch()
            (root / "scene.blend").touch()
            result = analyze_project_directory(root)
        self.assertEqual(result.project_types, ("GNS3", "Blender"))
        self.assertIn("gns3", result.suggested_tool_ids)
        self.assertIn("blender", result.suggested_tool_ids)

    def test_inspection_is_shallow_and_ignores_nested_markers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            nested = root / "subproject"
            nested.mkdir()
            (nested / "package.json").touch()
            result = analyze_project_directory(root)
        self.assertEqual(result.project_types, ())
        self.assertEqual(result.suggested_tool_ids, ())

    def test_unknown_project_is_kept_as_generic(self):
        with tempfile.TemporaryDirectory() as directory:
            result = analyze_project_directory(directory)
        self.assertEqual(result.project_types, ())
        self.assertTrue(any("générique" in note for note in result.notes))

    def test_invalid_project_path_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze_project_directory("/path/that/does/not/exist/phoenix")


class ProjectEnvironmentTests(unittest.TestCase):
    def test_python_manifest_without_environment_gets_isolation_recommendation(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "pyproject.toml").touch()
            with patch("core.subprocess.run", side_effect=[
                unittest.mock.Mock(returncode=0, stdout="Python 3.12.1", stderr=""),
                unittest.mock.Mock(returncode=0, stdout="v22.1.0", stderr=""),
                unittest.mock.Mock(returncode=0, stdout="10.8.0", stderr=""),
            ]):
                result = inspect_project_environment(directory)
        self.assertEqual(result.python_manifest, "pyproject.toml")
        self.assertIsNone(result.python_environment)
        self.assertTrue(any(".venv" in item for item in result.recommendations))

    def test_node_lockfile_selects_non_script_install_recommendation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package.json").touch()
            (root / "package-lock.json").touch()
            with patch("core.subprocess.run", side_effect=[
                unittest.mock.Mock(returncode=0, stdout="Python 3.12.1", stderr=""),
                unittest.mock.Mock(returncode=0, stdout="v22.1.0", stderr=""),
                unittest.mock.Mock(returncode=0, stdout="10.8.0", stderr=""),
            ]):
                result = inspect_project_environment(root)
        self.assertEqual(result.node_lockfile, "package-lock.json")
        self.assertTrue(any("npm ci --ignore-scripts" in item for item in result.recommendations))

    def test_existing_environments_are_detected_without_installing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "requirements.txt").touch()
            (root / ".venv").mkdir()
            (root / "package.json").touch()
            (root / "node_modules").mkdir()
            with patch("core.subprocess.run", return_value=unittest.mock.Mock(
                returncode=0, stdout="version", stderr=""
            )):
                result = inspect_project_environment(root)
        self.assertEqual(result.python_environment, ".venv")
        self.assertTrue(result.node_modules_present)
        self.assertTrue(any("existe déjà" in item for item in result.recommendations))

    def test_unknown_project_has_no_installation_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("core.subprocess.run", return_value=unittest.mock.Mock(
                returncode=0, stdout="version", stderr=""
            )):
                result = inspect_project_environment(directory)
        self.assertEqual(result.recommendations, (
            "Aucun manifeste Python ou Node.js reconnu ; aucune préparation proposée.",
        ))


class ProjectPreparationTests(unittest.TestCase):
    def test_python_environment_creation_is_proposed_but_not_executed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "requirements.txt").touch()
            actions = build_preparation_actions(root)
        self.assertEqual([item.action_id for item in actions], ["python-venv"])
        self.assertIn("-m", actions[0].command)
        self.assertIn("venv", actions[0].command)

    def test_python_requirements_install_requires_existing_venv_and_binary_wheels(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "requirements.txt").touch()
            (root / ".venv" / "bin").mkdir(parents=True)
            (root / ".venv" / "bin" / "python").touch()
            actions = build_preparation_actions(root)
        self.assertEqual([item.action_id for item in actions], ["python-requirements"])
        self.assertIn("--only-binary=:all:", actions[0].command)

    def test_node_install_requires_manifest_lockfile_and_absent_modules(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package.json").touch()
            (root / "package-lock.json").touch()
            with patch("core.shutil.which", return_value="/usr/bin/npm"):
                actions = build_preparation_actions(root)
        self.assertEqual([item.action_id for item in actions], ["node-npm-ci"])
        self.assertEqual(actions[0].command[-2:], ("ci", "--ignore-scripts"))

    def test_node_install_is_not_proposed_without_lockfile(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package.json").touch()
            with patch("core.shutil.which", return_value="/usr/bin/npm"):
                self.assertEqual(build_preparation_actions(root), ())

    def test_start_rejects_forged_command(self):
        from core import PreparationAction
        with tempfile.TemporaryDirectory() as directory:
            action = PreparationAction(
                "python-venv", "Bad command", ("sh", "-c", "touch compromised"),
                Path(directory), "not allowed",
            )
            with patch.dict("os.environ", {"XDG_STATE_HOME": directory}):
                with self.assertRaises(ValueError):
                    start_preparation(action)

    def test_start_creates_private_log_and_uses_no_shell(self):
        from core import PreparationAction
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "pyproject.toml").touch()
            action = build_preparation_actions(root)[0]
            fake_process = unittest.mock.Mock()
            fake_process.poll.return_value = None
            with patch.dict("os.environ", {"XDG_STATE_HOME": str(root / "state")}):
                with patch("core.subprocess.Popen", return_value=fake_process) as popen:
                    running = start_preparation(action)
            self.assertTrue(running.log_path.is_file())
            self.assertEqual(running.log_path.stat().st_mode & 0o777, 0o600)
            self.assertIs(popen.call_args.kwargs["shell"], False)
            self.assertEqual(popen.call_args.kwargs["stdin"], -3)
            running.log_handle.close()

    def test_cancel_requests_process_termination(self):
        from core import PreparationProcess
        process = unittest.mock.Mock()
        process.poll.return_value = None
        handle = unittest.mock.Mock()
        running = PreparationProcess(process, Path("/tmp/unused"), handle)
        running.cancel()
        process.terminate.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
