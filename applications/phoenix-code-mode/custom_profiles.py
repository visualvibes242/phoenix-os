"""Private persistence for user-defined Phoenix Code Mode workspace profiles."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import tempfile

from core import WorkspaceSpec, DEFAULT_WORKSPACES


class CustomWorkspaceStore:
    VERSION = 1
    MAX_PROFILES = 30
    ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,39}$")

    def __init__(self, file_path: str | Path | None = None) -> None:
        if file_path is None:
            config_home = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
            file_path = config_home / "phoenix-code-mode" / "workspaces.json"
        self.file_path = Path(file_path).expanduser()

    def _load(self) -> list[WorkspaceSpec]:
        try:
            raw = self.file_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        except (OSError, UnicodeError) as exc:
            raise ValueError("Impossible de lire les profils personnalisés") from exc
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("Fichier de profils invalide ; il est conservé sans modification") from exc
        if not isinstance(data, dict) or data.get("version") != self.VERSION:
            raise ValueError("Version de profils inconnue ; fichier conservé sans modification")
        entries = data.get("profiles")
        if not isinstance(entries, list) or len(entries) > self.MAX_PROFILES:
            raise ValueError("Liste de profils invalide ; fichier conservé sans modification")
        profiles = []
        seen = set()
        for item in entries:
            if not isinstance(item, dict):
                raise ValueError("Profil invalide ; fichier conservé sans modification")
            try:
                if (
                    not isinstance(item.get("workspace_id"), str)
                    or not isinstance(item.get("name"), str)
                    or not isinstance(item.get("description"), str)
                    or not isinstance(item.get("tool_ids"), list)
                    or not all(isinstance(tool_id, str) for tool_id in item["tool_ids"])
                ):
                    raise ValueError("Invalid profile field types")
                profile = WorkspaceSpec(
                    item["workspace_id"], item["name"], item["description"],
                    tuple(item["tool_ids"]),
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("Profil invalide ; fichier conservé sans modification") from exc
            if not self.ID_PATTERN.fullmatch(profile.workspace_id) or profile.workspace_id in seen:
                raise ValueError("Identifiant de profil invalide ou dupliqué")
            if len(profile.name) > 60 or len(profile.description) > 240:
                raise ValueError("Nom ou description trop long")
            if len(profile.tool_ids) > 20:
                raise ValueError("Trop d'outils dans un profil")
            seen.add(profile.workspace_id)
            profiles.append(profile)
        return profiles

    def list_profiles(self) -> tuple[WorkspaceSpec, ...]:
        return tuple(self._load())

    def save_profile(self, profile: WorkspaceSpec, valid_tool_ids: set[str]) -> None:
        profiles = self._load()
        reserved_ids = {item.workspace_id for item in DEFAULT_WORKSPACES}
        if profile.workspace_id in reserved_ids:
            raise ValueError("Cet identifiant est réservé à un profil intégré")
        if not self.ID_PATTERN.fullmatch(profile.workspace_id):
            raise ValueError("Identifiant invalide : utiliser des lettres minuscules, chiffres et tirets")
        if len(profile.name) > 60 or len(profile.description) > 240:
            raise ValueError("Le nom est limité à 60 caractères et la description à 240")
        if len(profile.tool_ids) > 20 or any(tool not in valid_tool_ids for tool in profile.tool_ids):
            raise ValueError("Le profil contient un outil inconnu ou trop d'outils")
        if profile.workspace_id in {item.workspace_id for item in profiles}:
            raise ValueError("Cet identifiant de profil existe déjà")
        if len(profiles) >= self.MAX_PROFILES:
            raise ValueError("La limite de 30 profils personnalisés est atteinte")
        profiles.append(profile)
        self._write(profiles)

    def update_profile(self, profile: WorkspaceSpec, valid_tool_ids: set[str]) -> None:
        profiles = self._load()
        reserved_ids = {item.workspace_id for item in DEFAULT_WORKSPACES}
        if profile.workspace_id in reserved_ids:
            raise ValueError("Cet identifiant est réservé à un profil intégré")
        if not self.ID_PATTERN.fullmatch(profile.workspace_id):
            raise ValueError("Identifiant de profil invalide")
        if len(profile.name) > 60 or len(profile.description) > 240:
            raise ValueError("Le nom est limité à 60 caractères et la description à 240")
        if len(profile.tool_ids) > 20 or any(tool not in valid_tool_ids for tool in profile.tool_ids):
            raise ValueError("Le profil contient un outil inconnu ou trop d'outils")
        if profile.workspace_id not in {item.workspace_id for item in profiles}:
            raise ValueError("Profil personnalisé introuvable")
        self._write([
            profile if item.workspace_id == profile.workspace_id else item
            for item in profiles
        ])

    def remove_profile(self, workspace_id: str) -> None:
        profiles = self._load()
        updated = [item for item in profiles if item.workspace_id != workspace_id]
        if len(updated) == len(profiles):
            raise ValueError("Profil personnalisé introuvable")
        self._write(updated)

    def _write(self, profiles: list[WorkspaceSpec]) -> None:
        directory = self.file_path.parent
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            directory.chmod(0o700)
        except OSError:
            pass
        fd, temporary = tempfile.mkstemp(prefix=".workspaces-", dir=directory)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump({
                    "version": self.VERSION,
                    "profiles": [{
                        "workspace_id": item.workspace_id,
                        "name": item.name,
                        "description": item.description,
                        "tool_ids": list(item.tool_ids),
                    } for item in profiles],
                }, handle, ensure_ascii=False, indent=2)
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
