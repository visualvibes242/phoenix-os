"""Private, local history for Phoenix Code Mode projects.

Only paths, display names, timestamps and workspace IDs are persisted. Project
contents, environment variables and tool output are never indexed here.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile


class ProjectHistory:
    VERSION = 1
    MAX_PROJECTS = 15

    def __init__(self, file_path: str | Path | None = None) -> None:
        if file_path is None:
            state_home = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
            file_path = state_home / "phoenix-code-mode" / "project-history.json"
        self.file_path = Path(file_path).expanduser()

    def _empty(self) -> dict:
        return {"version": self.VERSION, "projects": [], "excluded_paths": []}

    def _load(self) -> dict:
        try:
            raw = self.file_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return self._empty()
        except (OSError, UnicodeError) as exc:
            raise ValueError("Impossible de lire l'historique local") from exc
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, UnicodeError) as exc:
            raise ValueError("Historique illisible : fichier JSON invalide, conservé sans modification") from exc
        if not isinstance(data, dict) or data.get("version") != self.VERSION:
            raise ValueError("Version d'historique inconnue ; fichier conservé sans modification")
        projects = data.get("projects")
        excluded = data.get("excluded_paths")
        if not isinstance(projects, list) or not isinstance(excluded, list):
            raise ValueError("Structure d'historique invalide ; fichier conservé sans modification")
        clean_projects = []
        for item in projects:
            if (not isinstance(item, dict) or not isinstance(item.get("path"), str)
                    or not isinstance(item.get("name"), str)
                    or not isinstance(item.get("last_opened"), str)
                    or item.get("workspace_id") is not None and not isinstance(item.get("workspace_id"), str)):
                raise ValueError("Entrée d'historique invalide ; fichier conservé sans modification")
            clean_projects.append({
                "path": item["path"], "name": item["name"],
                "last_opened": item["last_opened"],
                "workspace_id": item.get("workspace_id"),
            })
        if not all(isinstance(path, str) for path in excluded):
            raise ValueError("Liste d'exclusion invalide ; fichier conservé sans modification")
        return {"version": self.VERSION, "projects": clean_projects, "excluded_paths": excluded}

    def _save(self, data: dict) -> None:
        directory = self.file_path.parent
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            directory.chmod(0o700)
        except OSError:
            pass
        fd, temporary = tempfile.mkstemp(prefix=".project-history-", dir=directory)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.file_path)
            try:
                self.file_path.chmod(0o600)
            except OSError:
                pass
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise

    @staticmethod
    def _resolve(path: str | Path) -> Path:
        try:
            resolved = Path(path).expanduser().resolve(strict=True)
        except (OSError, RuntimeError, ValueError) as exc:
            raise ValueError("Le dossier de projet n'existe pas ou est inaccessible") from exc
        if not resolved.is_dir():
            raise ValueError("Le chemin doit désigner un dossier")
        return resolved

    @staticmethod
    def _is_within(path: Path, parent: Path) -> bool:
        try:
            path.relative_to(parent)
            return True
        except ValueError:
            return False

    def list_projects(self) -> tuple[dict, ...]:
        data = self._load()
        valid = []
        for item in data["projects"]:
            try:
                path = Path(item["path"]).resolve(strict=True)
            except (OSError, RuntimeError, ValueError):
                continue
            if path.is_dir() and not self._is_excluded(path, data["excluded_paths"]):
                valid.append({**item, "path": str(path)})
        return tuple(valid)

    def list_exclusions(self) -> tuple[str, ...]:
        return tuple(self._load()["excluded_paths"])

    def _is_excluded(self, path: Path, exclusions: list[str]) -> bool:
        for raw in exclusions:
            try:
                excluded = Path(raw).resolve(strict=False)
            except (OSError, RuntimeError, ValueError):
                continue
            if self._is_within(path, excluded):
                return True
        return False

    def record(self, path: str | Path, workspace_id: str | None = None) -> None:
        project = self._resolve(path)
        data = self._load()
        if self._is_excluded(project, data["excluded_paths"]):
            return
        existing = next((item for item in data["projects"] if item["path"] == str(project)), None)
        selected_workspace = workspace_id if workspace_id is not None else (
            existing.get("workspace_id") if existing else None
        )
        data["projects"] = [item for item in data["projects"] if item["path"] != str(project)]
        data["projects"].insert(0, {
            "path": str(project), "name": project.name or str(project),
            "last_opened": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "workspace_id": selected_workspace,
        })
        data["projects"] = data["projects"][:self.MAX_PROJECTS]
        self._save(data)

    def remove(self, path: str | Path) -> None:
        project = self._resolve(path)
        data = self._load()
        data["projects"] = [item for item in data["projects"] if item["path"] != str(project)]
        self._save(data)

    def exclude(self, path: str | Path) -> None:
        folder = self._resolve(path)
        data = self._load()
        canonical = str(folder)
        if canonical not in data["excluded_paths"]:
            data["excluded_paths"].append(canonical)
        data["projects"] = [
            item for item in data["projects"]
            if not any(
                self._is_within(Path(item["path"]), Path(excluded))
                for excluded in data["excluded_paths"]
            )
        ]
        self._save(data)

    def unexclude(self, path: str | Path) -> None:
        folder = self._resolve(path)
        data = self._load()
        data["excluded_paths"] = [item for item in data["excluded_paths"] if item != str(folder)]
        self._save(data)
