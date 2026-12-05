"""Safe, dependency-light helpers for Phoenix Gaming Mode."""
import json
import os
import shlex
import shutil
import tempfile
from pathlib import Path

PROFILE_IDS = ("steam", "roblox", "roblox-studio", "custom")
DEFAULT_PROFILES = [
    {"id": "steam", "name": "Steam", "command": "steam", "description": "Lance Steam ou un jeu configuré dans Steam."},
    {"id": "roblox", "name": "Roblox", "command": "", "description": "Configure un lanceur compatible. La compatibilité Linux doit être vérifiée séparément."},
    {"id": "roblox-studio", "name": "Roblox Studio", "command": "", "description": "Configure un lanceur compatible. Aucune prise en charge Linux native n’est promise."},
    {"id": "custom", "name": "Jeu personnalisé", "command": "", "description": "Ajoute la commande de ton jeu ou de son lanceur."},
]

def default_config():
    return {"version": 1, "profiles": [dict(profile) for profile in DEFAULT_PROFILES]}

def validate_config(data):
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Format de configuration Gaming Mode inconnu.")
    profiles = data.get("profiles")
    if not isinstance(profiles, list):
        raise ValueError("La liste des profils est invalide.")
    by_id = {}
    for profile in profiles:
        if not isinstance(profile, dict):
            raise ValueError("Un profil est invalide.")
        profile_id = profile.get("id")
        if profile_id not in PROFILE_IDS or profile_id in by_id:
            raise ValueError("Identifiant de profil inconnu ou dupliqué.")
        name, command, description = profile.get("name"), profile.get("command", ""), profile.get("description", "")
        if not isinstance(name, str) or not name.strip() or len(name) > 60:
            raise ValueError("Nom de profil invalide.")
        if not isinstance(command, str) or len(command) > 2048:
            raise ValueError("Commande de lancement invalide.")
        if not isinstance(description, str) or len(description) > 300:
            raise ValueError("Description de profil invalide.")
        by_id[profile_id] = {"id": profile_id, "name": name.strip(), "command": command, "description": description}
    if set(by_id) != set(PROFILE_IDS):
        raise ValueError("Les quatre profils de base doivent être présents.")
    return {"version": 1, "profiles": [by_id[item] for item in PROFILE_IDS]}

def load_config(path):
    try:
        return validate_config(json.loads(Path(path).read_text(encoding="utf-8")))
    except FileNotFoundError:
        return default_config()
    except (OSError, json.JSONDecodeError, ValueError):
        return default_config()

def save_config(path, data):
    validated = validate_config(data)
    config_path = Path(path)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".gaming-mode-", dir=config_path.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(validated, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, config_path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass

def parse_command(command):
    if not isinstance(command, str) or not command.strip():
        raise ValueError("Renseigne une commande de lancement.")
    try:
        argv = shlex.split(command, posix=True)
    except ValueError as error:
        raise ValueError(f"Commande mal formée : {error}") from error
    if not argv or any("\x00" in part for part in argv):
        raise ValueError("Commande vide ou caractère interdit.")
    return argv

def build_launch_argv(command, use_gamemode=False, use_mangohud=False, which=shutil.which):
    argv = parse_command(command)
    executable = argv[0]
    if os.path.sep in executable:
        if not os.path.isfile(executable) or not os.access(executable, os.X_OK):
            raise ValueError("Le programme indiqué est introuvable ou non exécutable.")
    else:
        resolved = which(executable)
        if resolved is None:
            raise ValueError(f"Commande introuvable : {executable}")
        argv[0] = resolved
    if use_mangohud:
        wrapper = which("mangohud")
        if wrapper is None:
            raise ValueError("MangoHud n’est pas installé.")
        argv.insert(0, wrapper)
    if use_gamemode:
        wrapper = which("gamemoderun")
        if wrapper is None:
            raise ValueError("GameMode n’est pas installé.")
        argv.insert(0, wrapper)
    return argv

def config_path_from_env(env=None):
    env = os.environ if env is None else env
    base = env.get("XDG_CONFIG_HOME") or str(Path(env.get("HOME", str(Path.home()))) / ".config")
    return str(Path(base) / "phoenix-os" / "gaming-mode.json")
