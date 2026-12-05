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

    def export_profiles(self, destination: str | Path, tool_settings_store=None) -> int:
        profiles = self._load()
        target = Path(destination).expanduser()
        payload = {
            "version": self.VERSION,
            "profiles": [{
                "workspace_id": item.workspace_id,
                "name": item.name,
                "description": item.description,
                "tool_ids": list(item.tool_ids),
            } for item in profiles],,
            "tool_settings": (
                tool_settings_store.export_for_profiles(
                    {item.workspace_id for item in profiles}
                ) if tool_settings_store is not None else {}
            )
        }
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".phoenix-profiles-", dir=target.parent)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, target)
            try:
                target.chmod(0o600)
            except OSError:
                pass
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise
        return len(profiles)

    def preview_import_bundle(self, source: str | Path, valid_tool_ids: set[str], tool_settings_store=None):
        path = Path(source).expanduser()
        try:
            if path.stat().st_size > 2 * 1024 * 1024:
                raise ValueError("Fichier d'importation trop volumineux (maximum 2 Mio)")
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError("Fichier d'importation illisible ou JSON invalide") from exc
        if not isinstance(data, dict) or data.get("version") != self.VERSION:
            raise ValueError("Format ou version de fichier non pris en charge")
        entries = data.get("profiles")
        if not isinstance(entries, list) or not entries or len(entries) > self.MAX_PROFILES:
            raise ValueError("Le fichier doit contenir entre 1 et 30 profils")
        imported = []
        seen = set()
        reserved = {item.workspace_id for item in DEFAULT_WORKSPACES}
        for item in entries:
            if not isinstance(item, dict):
                raise ValueError("Entrée de profil invalide")
            if (not isinstance(item.get("workspace_id"), str)
                or not isinstance(item.get("name"), str)
                or not isinstance(item.get("description"), str)
                or not isinstance(item.get("tool_ids"), list)
                or not all(isinstance(tool_id, str) for tool_id in item["tool_ids"])):
                raise ValueError("Champs de profil invalides")
            profile = WorkspaceSpec(item["workspace_id"], item["name"], item["description"], tuple(item["tool_ids"]))
            if not self.ID_PATTERN.fullmatch(profile.workspace_id) or profile.workspace_id in seen or profile.workspace_id in reserved:
                raise ValueError(f"Identifiant invalide ou réservé : {profile.workspace_id}")
            if not profile.name.strip() or len(profile.name) > 60 or len(profile.description) > 240:
                raise ValueError(f"Nom ou description invalide : {profile.workspace_id}")
            if len(profile.tool_ids) > 20 or len(set(profile.tool_ids)) != len(profile.tool_ids):
                raise ValueError(f"Liste d'outils invalide : {profile.workspace_id}")
            unknown = set(profile.tool_ids) - valid_tool_ids
            if unknown:
                raise ValueError(f"Outils non disponibles dans cette version : {', '.join(sorted(unknown))}")
            seen.add(profile.workspace_id)
            imported.append(profile)
        existing = {item.workspace_id for item in self._load()}
        conflicts = existing & seen
        if conflicts:
            raise ValueError(f"Identifiants déjà utilisés : {', '.join(sorted(conflicts))}. Aucun profil importé.")
        if len(existing) + len(imported) > self.MAX_PROFILES:
            raise ValueError("L'import dépasserait la limite de 30 profils personnalisés")
        imported_profiles = tuple(imported)
        raw_settings = data.get("tool_settings", {})
        if tool_settings_store is None:
            if raw_settings:
                raise ValueError("Ce fichier contient des réglages d'outils ; leur importateur n'est pas disponible")
            imported_settings = {}
        else:
            imported_settings = tool_settings_store.preview_import(
                raw_settings, seen, valid_tool_ids
            )
        return imported_profiles, imported_settings

    def preview_import(self, source: str | Path, valid_tool_ids: set[str]) -> tuple[WorkspaceSpec, ...]:
        profiles, _settings = self.preview_import_bundle(source, valid_tool_ids)
        return profiles

    def import_profiles(
        self, source: str | Path, valid_tool_ids: set[str], tool_settings_store=None
    ) -> int:
        imported, imported_settings = self.preview_import_bundle(
            source, valid_tool_ids, tool_settings_store
        )
        existing = self._load()
        self._write([*existing, *imported])
        try:
            if tool_settings_store is not None:
                tool_settings_store.import_validated(imported_settings)
        except Exception:
            self._write(existing)
            raise
        return len(imported)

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
