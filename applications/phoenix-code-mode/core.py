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
) -> tuple[list[str], Path | None]:
    """Build argv and cwd separately. No shell parsing or interpolation is used."""
    if not resolved_executable or "\x00" in resolved_executable:
        raise ValueError("Invalid resolved executable")
    project = validate_project_directory(project_directory) if project_directory is not None else None
    argv = [resolved_executable]
    cwd = project if spec.uses_project_as_cwd else None
    if project is not None and spec.accepts_project_path:
        argv.append(str(project))
    return argv, cwd


def launch_tool(
    spec: ToolSpec,
    project_directory: str | Path | None = None,
    popen: Callable[..., object] = subprocess.Popen,
) -> object:
    """Launch one detected tool without a shell; the caller owns the returned process."""
    resolved = shutil.which(spec.executable)
    if resolved is None:
        raise FileNotFoundError(f"{spec.name} is not installed or not available in PATH")
    argv, cwd = build_launch_command(spec, resolved, project_directory)
    return popen(argv, cwd=str(cwd) if cwd is not None else None, shell=False, close_fds=True)
