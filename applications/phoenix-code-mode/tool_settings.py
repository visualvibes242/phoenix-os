"""Per-workspace, per-tool launch preferences for Phoenix Code Mode."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import shlex


class ToolSettingsStore:
    VERSION = 1
    MAX_ARGUMENTS = 10
    MAX_ARGUMENT_LENGTH = 160

    def __init__(self, file_path: str | Path | None = None) -> None:
        if file_path is None:
            config_home = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
            file_path = config_home / "phoenix-code-mode" / "tool-settings.json"
        self.file_path = Path(file_path).expanduser()

    @staticmethod
    def _key(workspace_id: str, tool_id: str) -> str:
        for value in (workspace_id, tool_id):
            if not value or len(value) > 64 or any(
                ch not in "abcdefghijklmnopqrstuvwxyz0123456789-" for ch in value
            ):
                raise ValueError("Identifiant de profil ou d'outil invalide")
        return f"{workspace_id}:{tool_id}"

    @classmethod
    def validate(cls, arguments: str, working_directory: str) -> dict:
        if not isinstance(arguments, str) or not isinstance(working_directory, str):
            raise ValueError("Réglages invalides")
        if len(arguments) > 1000 or "\x00" in arguments or "\n" in arguments or "\r" in arguments:
            raise ValueError("Arguments trop longs ou contenant des caractères interdits")
        try:
            parsed = shlex.split(arguments, posix=True)
        except ValueError as exc:
            raise ValueError("Syntaxe des arguments invalide") from exc
        if len(parsed) > cls.MAX_ARGUMENTS or any(
            not item or len(item) > cls.MAX_ARGUMENT_LENGTH or "\x00" in item
            for item in parsed
        ):
            raise ValueError("Maximum 10 arguments de 160 caractères chacun")
        if len(working_directory) > 1024 or "\x00" in working_directory:
            raise ValueError("Chemin de travail invalide ou trop long")
        if working_directory:
            path = Path(working_directory).expanduser()
            if not path.is_absolute() or not path.is_dir():
                raise ValueError("Le dossier de travail doit être un dossier existant avec un chemin absolu")
            working_directory = str(path.resolve())
        return {"arguments": parsed, "working_directory": working_directory}

    def _load(self) -> dict:
        try:
            raw = self.file_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {}
        except (OSError, UnicodeError) as exc:
            raise ValueError("Impossible de lire les réglages des outils") from exc
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("Fichier de réglages invalide ; il est conservé") from exc
        if not isinstance(data, dict) or data.get("version") != self.VERSION or not isinstance(data.get("settings"), dict):
            raise ValueError("Version ou structure de réglages inconnue ; fichier conservé")
        settings = {}
        for key, value in data["settings"].items():
            if not isinstance(key, str) or ":" not in key or not isinstance(value, dict):
                raise ValueError("Entrée de réglage invalide ; fichier conservé")
            arguments = value.get("arguments", [])
            cwd = value.get("working_directory", "")
            if not isinstance(arguments, list) or not all(isinstance(arg, str) for arg in arguments):
                raise ValueError("Arguments enregistrés invalides")
            validated = self.validate(shlex.join(arguments), cwd)
            settings[key] = validated
        return settings

    def get(self, workspace_id: str, tool_id: str) -> dict:
        key = self._key(workspace_id, tool_id)
        return self._load().get(key, {"arguments": [], "working_directory": ""})

    def set(self, workspace_id: str, tool_id: str, arguments: str, working_directory: str) -> None:
        key = self._key(workspace_id, tool_id)
        value = self.validate(arguments, working_directory)
        settings = self._load()
        if not value["arguments"] and not value["working_directory"]:
            settings.pop(key, None)
        else:
            settings[key] = value
        self._write(settings)

    def _write(self, settings: dict) -> None:
        directory = self.file_path.parent
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            directory.chmod(0o700)
        except OSError:
            pass
        fd, temporary = tempfile.mkstemp(prefix=".tool-settings-", dir=directory)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump({"version": self.VERSION, "settings": settings}, handle, ensure_ascii=False, indent=2)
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
