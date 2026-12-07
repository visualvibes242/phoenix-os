"""Small, dependency-free core for Phoenix Code Mode's first prototype.

This module deliberately does not import GTK or start background services.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
from typing import Callable, Sequence


@dataclass(frozen=True)
class ToolSpec:
    tool_id: str
    name: str
    category: str
    executable: str
    description: str
    accepts_project_path: bool = False
    uses_project_as_cwd: bool = False
    compatibility: str = "to-verify"

    def __post_init__(self) -> None:
        if not self.tool_id or any(ch not in "abcdefghijklmnopqrstuvwxyz0123456789-" for ch in self.tool_id):
            raise ValueError("Invalid tool identifier")
        if not self.executable or "\x00" in self.executable:
            raise ValueError("Invalid executable")
        if self.accepts_project_path and self.uses_project_as_cwd:
            raise ValueError("A tool cannot use both project argument and project cwd")


@dataclass(frozen=True)
class ToolAvailability:
    spec: ToolSpec
    available: bool
    resolved_executable: str | None


@dataclass(frozen=True)
class WorkspaceSpec:
    workspace_id: str
    name: str
    description: str
    tool_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.workspace_id or any(
            ch not in "abcdefghijklmnopqrstuvwxyz0123456789-" for ch in self.workspace_id
        ):
            raise ValueError("Invalid workspace identifier")
        if not self.name.strip() or not self.description.strip():
            raise ValueError("Workspace name and description are required")
        if not self.tool_ids or len(self.tool_ids) != len(set(self.tool_ids)):
            raise ValueError("A workspace needs unique tool identifiers")


DEFAULT_WORKSPACES: tuple[WorkspaceSpec, ...] = (
    WorkspaceSpec("general-dev", "Développement général",
                  "Un environnement polyvalent pour ouvrir et gérer des projets.",
                  ("vscode", "terminal", "git")),
    WorkspaceSpec("python", "Python",
                  "Écrire, exécuter et versionner des projets Python.",
                  ("vscode", "terminal", "python", "git")),
    WorkspaceSpec("web-node", "Web / Node.js",
                  "Développer des applications Web avec l'écosystème Node.js.",
                  ("vscode", "terminal", "node", "git")),
    WorkspaceSpec("networking", "Réseaux et télécommunications",
                  "Analyser le trafic et administrer des équipements et systèmes.",
                  ("terminal", "ssh", "wireshark", "nmap", "packet-tracer")),
    WorkspaceSpec("gns3-lab", "Laboratoire GNS3",
                  "Préparer un laboratoire réseau virtuel avec les outils associés.",
                  ("terminal", "gns3", "wireshark", "ssh")),
    WorkspaceSpec("3d-creation", "Création 3D",
                  "Créer et travailler sur des scènes et projets 3D.",
                  ("blender",)),
)


class WorkspaceCatalog:
    """Declarative workspace profiles; selecting one never launches tools."""

    def __init__(
        self,
        tools: ToolCatalog | None = None,
        workspaces: Sequence[WorkspaceSpec] = DEFAULT_WORKSPACES,
    ) -> None:
        self._tools = tools or ToolCatalog()
        self._workspaces: dict[str, WorkspaceSpec] = {}
        for workspace in workspaces:
            if workspace.workspace_id in self._workspaces:
                raise ValueError(f"Duplicate workspace identifier: {workspace.workspace_id}")
            for tool_id in workspace.tool_ids:
                self._tools.get(tool_id)
            self._workspaces[workspace.workspace_id] = workspace

    def list_workspaces(self) -> tuple[WorkspaceSpec, ...]:
        return tuple(self._workspaces.values())

    def get(self, workspace_id: str) -> WorkspaceSpec:
        try:
            return self._workspaces[workspace_id]
        except KeyError as exc:
            raise ValueError(f"Unknown workspace: {workspace_id}") from exc

    def inspect(self, workspace_id: str) -> tuple[ToolAvailability, ...]:
        workspace = self.get(workspace_id)
        return tuple(self._tools.detect(tool_id) for tool_id in workspace.tool_ids)


DEFAULT_TOOLS: tuple[ToolSpec, ...] = (
    ToolSpec("vscode", "Visual Studio Code", "editor", "code", "Open a project in VS Code.", True),
    ToolSpec("terminal", "Terminal", "terminal", "xfce4-terminal", "Open a real terminal in the selected project.", False, True),
    ToolSpec("python", "Python 3", "language", "python3", "Python interpreter."),
    ToolSpec("node", "Node.js", "language", "node", "Node.js runtime."),
    ToolSpec("git", "Git", "version-control", "git", "Git version control."),
    ToolSpec("ssh", "OpenSSH client", "remote-access", "ssh", "Secure remote shell client."),
    ToolSpec("wireshark", "Wireshark", "network", "wireshark", "Network protocol analyzer."),
    ToolSpec("nmap", "Nmap", "network", "nmap", "Network discovery and auditing tool."),
    ToolSpec("gns3", "GNS3", "network-lab", "gns3", "Network laboratory interface; prerequisites require separate validation.", compatibility="conditional"),
    ToolSpec("packet-tracer", "Cisco Packet Tracer", "network-lab", "packettracer", "Cisco network simulator; installation and compatibility require validation.", compatibility="conditional"),
    ToolSpec("blender", "Blender", "3d", "blender", "3D creation suite."),
)


class ToolCatalog:
    """Read-only catalogue with on-demand executable detection."""

    def __init__(self, tools: Sequence[ToolSpec] = DEFAULT_TOOLS) -> None:
        self._tools: dict[str, ToolSpec] = {}
        for spec in tools:
            if spec.tool_id in self._tools:
                raise ValueError(f"Duplicate tool identifier: {spec.tool_id}")
            self._tools[spec.tool_id] = spec

    def list_tools(self) -> tuple[ToolSpec, ...]:
        return tuple(self._tools.values())

    def get(self, tool_id: str) -> ToolSpec:
        try:
            return self._tools[tool_id]
        except KeyError as exc:
            raise ValueError(f"Unknown tool: {tool_id}") from exc

    def detect(self, tool_id: str) -> ToolAvailability:
        spec = self.get(tool_id)
        resolved = shutil.which(spec.executable)
        return ToolAvailability(spec, resolved is not None, resolved)

    def detect_all(self) -> tuple[ToolAvailability, ...]:
        return tuple(self.detect(spec.tool_id) for spec in self._tools.values())



@dataclass(frozen=True)
class ProjectAnalysis:
    project_directory: Path
    project_types: tuple[str, ...]
    markers: tuple[str, ...]
    suggested_tool_ids: tuple[str, ...]
    notes: tuple[str, ...]


PROJECT_MARKERS: dict[str, tuple[str, ...]] = {
    "Python": ("pyproject.toml", "requirements.txt", "setup.py", "setup.cfg", "Pipfile", "manage.py"),
    "Web / Node.js": ("package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
                      "vite.config.js", "vite.config.ts", "next.config.js", "next.config.ts"),
    "Git": (".git",),
    "Conteneurisation": ("Dockerfile", "compose.yaml", "compose.yml", "docker-compose.yml"),
    "GNS3": (),
    "Blender": (),
}

PROJECT_TOOL_SUGGESTIONS: dict[str, tuple[str, ...]] = {
    "Python": ("vscode", "terminal", "python", "git"),
    "Web / Node.js": ("vscode", "terminal", "node", "git"),
    "Git": ("terminal", "git"),
    "Conteneurisation": ("terminal", "vscode"),
    "GNS3": ("gns3", "wireshark", "terminal"),
    "Blender": ("blender",),
}


def analyze_project_directory(path: str | Path) -> ProjectAnalysis:
    """Inspect only immediate entry names; never reads, executes, or changes project files."""
    project = validate_project_directory(path)
    try:
        names = {entry.name for entry in project.iterdir()}
    except OSError as exc:
        raise ValueError("Project directory cannot be inspected") from exc

    detected: list[str] = []
    markers: list[str] = []
    suggestions: list[str] = []
    for project_type, candidates in PROJECT_MARKERS.items():
        matched = [name for name in candidates if name in names]
        if project_type == "GNS3":
            matched.extend(sorted(name for name in names if name.lower().endswith(".gns3")))
        elif project_type == "Blender":
            matched.extend(sorted(name for name in names if name.lower().endswith(".blend")))
        if matched:
            detected.append(project_type)
            markers.extend(matched)
            for tool_id in PROJECT_TOOL_SUGGESTIONS[project_type]:
                if tool_id not in suggestions:
                    suggestions.append(tool_id)

    notes: list[str] = []
    if "package.json" in names:
        notes.append("Le manifeste package.json a été repéré ; ses scripts et dépendances n'ont pas été lus.")
    if ".git" in names:
        notes.append("Un dépôt Git semble présent ; son état et ses modifications n'ont pas été consultés.")
    if not detected:
        notes.append("Aucun marqueur reconnu à la racine ; le dossier reste utilisable comme projet générique.")

    return ProjectAnalysis(
        project_directory=project,
        project_types=tuple(detected),
        markers=tuple(markers),
        suggested_tool_ids=tuple(suggestions),
        notes=tuple(notes),
    )



@dataclass(frozen=True)
class ProjectEnvironment:
    """Read-only summary of language runtimes and existing project environments."""
    python_version: str | None
    node_version: str | None
    npm_version: str | None
    python_manifest: str | None
    python_environment: str | None
    node_manifest: str | None
    node_lockfile: str | None
    node_modules_present: bool
    recommendations: tuple[str, ...]


def inspect_project_environment(path: str | Path) -> ProjectEnvironment:
    """Inspect known filenames and runtime versions; never installs or executes project code."""
    import sys

    project = validate_project_directory(path)
    names = {entry.name for entry in project.iterdir()}

    def version(command: list[str]) -> str | None:
        try:
            result = subprocess.run(
                command, cwd=project, shell=False, capture_output=True,
                text=True, timeout=3, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if result.returncode != 0:
            return None
        output = (result.stdout or result.stderr).strip().splitlines()
        return output[0][:120] if output else None

    python_version = version([sys.executable, "--version"])
    node_version = version(["node", "--version"])
    npm_version = version(["npm", "--version"])

    python_manifests = ("pyproject.toml", "requirements.txt", "Pipfile", "setup.py", "setup.cfg")
    python_manifest = next((name for name in python_manifests if name in names), None)
    python_environment = next(
        (name for name in (".venv", "venv", "env") if (project / name).is_dir()),
        None,
    )
    node_manifest = "package.json" if "package.json" in names else None
    node_lockfile = next(
        (name for name in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock") if name in names),
        None,
    )
    node_modules_present = (project / "node_modules").is_dir()

    recommendations: list[str] = []
    if python_manifest and not python_environment:
        recommendations.append("Python : créer un environnement isolé .venv avant d'installer les dépendances.")
    elif python_manifest and python_environment:
        recommendations.append(f"Python : environnement existant détecté ({python_environment}). Vérifier son interpréteur avant utilisation.")
    if node_manifest and not node_modules_present:
        if node_lockfile == "package-lock.json":
            recommendations.append("Node.js : installer depuis le verrouillage avec « npm ci --ignore-scripts » après confirmation.")
        elif node_lockfile == "pnpm-lock.yaml":
            recommendations.append("Node.js : utiliser pnpm install --ignore-scripts après confirmation.")
        elif node_lockfile == "yarn.lock":
            recommendations.append("Node.js : utiliser yarn install --ignore-scripts après confirmation.")
        else:
            recommendations.append("Node.js : aucun verrouillage détecté ; examiner package.json avant toute installation.")
    elif node_manifest and node_modules_present:
        recommendations.append("Node.js : node_modules existe déjà ; vérifier la cohérence des dépendances.")
    if not python_manifest and not node_manifest:
        recommendations.append("Aucun manifeste Python ou Node.js reconnu ; aucune préparation proposée.")
    return ProjectEnvironment(
        python_version, node_version, npm_version, python_manifest,
        python_environment, node_manifest, node_lockfile,
        node_modules_present, tuple(recommendations),
    )


@dataclass(frozen=True)
class PreparationAction:
    action_id: str
    title: str
    command: tuple[str, ...]
    working_directory: Path
    explanation: str


@dataclass
class PreparationProcess:
    process: subprocess.Popen
    log_path: Path
    log_handle: object

    def poll(self) -> int | None:
        code = self.process.poll()
        if code is not None and not self.log_handle.closed:
            self.log_handle.flush()
            self.log_handle.close()
        return code

    def cancel(self) -> None:
        if self.process.poll() is None:
            self.process.terminate()


def build_preparation_actions(path: str | Path) -> tuple[PreparationAction, ...]:
    """Return allowlisted preparation actions; never executes them."""
    import sys

    project = validate_project_directory(path)
    try:
        names = {entry.name for entry in project.iterdir()}
    except OSError as exc:
        raise ValueError("Project directory cannot be inspected") from exc
    actions: list[PreparationAction] = []
    if any(name in names for name in ("pyproject.toml", "requirements.txt", "Pipfile", "setup.py", "setup.cfg")):
        if not any((project / name).is_dir() for name in (".venv", "venv", "env")):
            actions.append(PreparationAction(
                "python-venv", "Créer l'environnement Python .venv",
                (sys.executable, "-m", "venv", str(project / ".venv")),
                project, "Crée uniquement .venv ; aucune dépendance du projet n'est installée.",
            ))
        if "requirements.txt" in names and (project / ".venv").is_dir():
            python = project / ".venv" / "bin" / "python"
            if python.is_file():
                actions.append(PreparationAction(
                    "python-requirements", "Installer requirements.txt (roues binaires uniquement)",
                    (str(python), "-m", "pip", "install", "--only-binary=:all:", "-r", "requirements.txt"),
                    project, "Utilise l'environnement .venv et refuse les paquets nécessitant une compilation source.",
                ))
    if "package.json" in names and "package-lock.json" in names and not (project / "node_modules").exists():
        npm = shutil.which("npm")
        if npm:
            actions.append(PreparationAction(
                "node-npm-ci", "Installer les dépendances Node.js (scripts désactivés)",
                (npm, "ci", "--ignore-scripts"), project,
                "Suit package-lock.json et désactive les scripts lifecycle npm.",
            ))
    return tuple(actions)


def start_preparation(action: PreparationAction) -> PreparationProcess:
    """Start one previously displayed allowlisted action and persist its output privately."""
    import os

    project = validate_project_directory(action.working_directory)
    allowed = {item.action_id: item for item in build_preparation_actions(project)}
    approved = allowed.get(action.action_id)
    if approved != action:
        raise ValueError("Preparation action is not valid for this project state")
    state_home = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    log_dir = state_home / "phoenix-code-mode" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        log_dir.chmod(0o700)
    except OSError:
        pass
    stamp = __import__("datetime").datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = log_dir / f"{stamp}-{action.action_id}.log"
    handle = log_path.open("x", encoding="utf-8")
    try:
        handle.write(f"Action: {action.title}\\nDossier: {project}\\nCommande: {list(action.command)!r}\\n\\n")
        handle.flush()
        process = subprocess.Popen(
            list(action.command), cwd=str(project), stdin=subprocess.DEVNULL,
            stdout=handle, stderr=subprocess.STDOUT, shell=False, close_fds=True,
            start_new_session=True,
        )
    except Exception:
        handle.close()
        try:
            log_path.unlink()
        except OSError:
            pass
        raise
    try:
        log_path.chmod(0o600)
    except OSError:
        pass
    return PreparationProcess(process, log_path, handle)

def validate_project_directory(path: str | Path) -> Path:
    """Resolve an existing project directory; never create or execute anything."""
    if not isinstance(path, (str, Path)) or not str(path).strip():
        raise ValueError("A project directory is required")
    candidate = Path(path).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValueError("Project directory does not exist or cannot be resolved") from exc
    if not resolved.is_dir():
        raise ValueError("Project path must be a directory")
    return resolved


def build_launch_command(
    spec: ToolSpec,
    resolved_executable: str,
    project_directory: str | Path | None = None,
    extra_arguments: Sequence[str] = (),
    working_directory: str | Path | None = None,
) -> tuple[list[str], Path | None]:
    """Build argv and cwd separately. No shell parsing or interpolation is used."""
    if not resolved_executable or "\x00" in resolved_executable:
        raise ValueError("Invalid resolved executable")
    project = validate_project_directory(project_directory) if project_directory is not None else None
    if not isinstance(extra_arguments, (list, tuple)) or len(extra_arguments) > 10:
        raise ValueError("Invalid launch arguments")
    if any(not isinstance(arg, str) or not arg or len(arg) > 160 or "\\x00" in arg for arg in extra_arguments):
        raise ValueError("Invalid launch argument")
    argv = [resolved_executable, *extra_arguments]
    cwd = project if spec.uses_project_as_cwd else None
    if working_directory is not None and str(working_directory).strip():
        custom_cwd = validate_project_directory(working_directory)
        cwd = custom_cwd
    if project is not None and spec.accepts_project_path:
        argv.append(str(project))
    return argv, cwd


def launch_tool(
    spec: ToolSpec,
    project_directory: str | Path | None = None,
    popen: Callable[..., object] = subprocess.Popen,
    extra_arguments: Sequence[str] = (),
    working_directory: str | Path | None = None,
) -> object:
    """Launch one detected tool without a shell; the caller owns the returned process."""
    resolved = shutil.which(spec.executable)
    if resolved is None:
        raise FileNotFoundError(f"{spec.name} is not installed or not available in PATH")
    argv, cwd = build_launch_command(
        spec, resolved, project_directory, extra_arguments, working_directory
    )
    return popen(argv, cwd=str(cwd) if cwd is not None else None, shell=False, close_fds=True)
