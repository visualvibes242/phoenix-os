"""Safe, dependency-light helpers for Phoenix Gaming Mode."""
import json
import os
import re
import shlex
import signal
import shutil
import subprocess
import time
import tempfile
from pathlib import Path

PROFILE_IDS = ("steam", "roblox", "roblox-studio", "custom")
DEFAULT_PROFILES = [
    {"id": "steam", "name": "Steam", "command": "steam", "description": "Lance Steam ou un jeu configuré dans Steam.", "process_names": []},
    {"id": "roblox", "name": "Roblox", "command": "", "description": "Configure un lanceur compatible. La compatibilité Linux doit être vérifiée séparément.", "process_names": []},
    {"id": "roblox-studio", "name": "Roblox Studio", "command": "", "description": "Configure un lanceur compatible. Aucune prise en charge Linux native n’est promise.", "process_names": []},
    {"id": "custom", "name": "Jeu personnalisé", "command": "", "description": "Ajoute la commande de ton jeu ou de son lanceur.", "process_names": []},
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
        process_names = profile.get("process_names", [])
        if not isinstance(process_names, list) or len(process_names) > 20:
            raise ValueError("La liste des exécutables à reconnaître est invalide.")
        normalized_names = []
        for executable_name in process_names:
            if (not isinstance(executable_name, str) or not executable_name.strip()
                    or len(executable_name.strip()) > 128
                    or "/" in executable_name or "\\\\" in executable_name
                    or "\\x00" in executable_name
                    or executable_name.strip() in (".", "..")):
                raise ValueError("Un nom d’exécutable configuré est invalide.")
            normalized = executable_name.strip().casefold()
            if normalized not in normalized_names:
                normalized_names.append(normalized)
        by_id[profile_id] = {
            "id": profile_id, "name": name.strip(), "command": command,
            "description": description, "process_names": normalized_names,
        }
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


def parse_cpu_counters(stat_text):
    """Return aggregate CPU counters from the first /proc/stat cpu line."""
    first = next((line for line in stat_text.splitlines() if line.startswith("cpu ")), None)
    if first is None:
        raise ValueError("Compteurs CPU indisponibles.")
    values = [int(value) for value in first.split()[1:]]
    if len(values) < 4:
        raise ValueError("Compteurs CPU incomplets.")
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    return sum(values), idle


def calculate_cpu_percent(previous, current):
    """Calculate CPU utilization between two aggregate counter samples."""
    if previous is None:
        return None
    previous_total, previous_idle = previous
    current_total, current_idle = current
    total_delta = current_total - previous_total
    idle_delta = current_idle - previous_idle
    if total_delta <= 0 or idle_delta < 0:
        return None
    return round(max(0.0, min(100.0, (total_delta - idle_delta) * 100.0 / total_delta)), 1)


def parse_memory_status(meminfo_text):
    """Return used and total memory in MiB using /proc/meminfo."""
    values = {}
    for line in meminfo_text.splitlines():
        key, separator, remainder = line.partition(":")
        if separator:
            parts = remainder.strip().split()
            if parts and parts[0].isdigit():
                values[key] = int(parts[0])
    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    if total is None or available is None or total <= 0:
        raise ValueError("Informations mémoire indisponibles.")
    used = max(0, total - available)
    return {
        "used_mib": round(used / 1024),
        "total_mib": round(total / 1024),
        "percent": round(used * 100.0 / total, 1),
    }


def read_temperature_celsius(sys_root="/sys"):
    """Read available thermal-zone and hwmon temperatures; return the maximum."""
    root = Path(sys_root)
    readings = []
    candidates = list(root.glob("class/thermal/thermal_zone*/temp"))
    candidates.extend(root.glob("class/hwmon/hwmon*/temp*_input"))
    for candidate in candidates:
        try:
            raw = candidate.read_text(encoding="ascii").strip()
            value = float(raw)
            # Linux thermal sysfs normally reports millidegrees Celsius.
            if value > 1000:
                value /= 1000.0
            if -20.0 <= value <= 150.0:
                readings.append(value)
        except (OSError, ValueError):
            continue
    return round(max(readings), 1) if readings else None



PERFORMANCE_PROFILES = {
    "balanced": {
        "name": "Équilibré",
        "description": "Compromis général ; aucun réglage système n’est modifié.",
    },
    "performance": {
        "name": "Performance",
        "description": "Profil orienté réactivité ; les optimisations système restent à implémenter et valider.",
    },
    "economy": {
        "name": "Économie",
        "description": "Profil orienté sobriété ; aucune limite CPU ou modification matérielle n’est appliquée à ce stade.",
    },
}


def evaluate_performance_policy(profile_id, metrics):
    """Evaluate a requested game profile and return advisory-only safety guidance."""
    if profile_id not in PERFORMANCE_PROFILES:
        raise ValueError("Profil de performances inconnu.")
    metrics = metrics if isinstance(metrics, dict) else {}
    memory = metrics.get("memory") or {}
    temperature = metrics.get("temperature_c")
    memory_percent = memory.get("percent")
    try:
        temperature = float(temperature) if temperature is not None else None
    except (TypeError, ValueError):
        temperature = None
    try:
        memory_percent = float(memory_percent) if memory_percent is not None else None
    except (TypeError, ValueError):
        memory_percent = None

    warnings = []
    suggested_profile = profile_id
    thermal_state = "unknown"
    if temperature is not None and 0 <= temperature <= 150:
        if temperature >= 95:
            thermal_state = "critical"
            suggested_profile = "economy"
            warnings.append("Température critique détectée : privilégier le profil Économie et vérifier le refroidissement.")
        elif temperature >= 85:
            thermal_state = "hot"
            suggested_profile = "economy"
            warnings.append("Température élevée : le profil Performance est déconseillé.")
        else:
            thermal_state = "normal"

    if memory_percent is not None and 0 <= memory_percent <= 100:
        if memory_percent >= 95:
            warnings.append("Mémoire presque saturée : fermer les applications inutiles peut éviter la pagination.")
        elif memory_percent >= 85:
            warnings.append("Pression mémoire élevée : surveiller les applications ouvertes.")

    return {
        "requested_profile": profile_id,
        "suggested_profile": suggested_profile,
        "thermal_state": thermal_state,
        "warnings": warnings,
        "advisory_only": True,
    }


def read_system_metrics(previous_cpu=None, proc_root="/proc", sys_root="/sys"):
    """Read lightweight Linux CPU, RAM and thermal metrics without extra dependencies."""
    proc = Path(proc_root)
    current_cpu = parse_cpu_counters((proc / "stat").read_text(encoding="ascii"))
    memory = parse_memory_status((proc / "meminfo").read_text(encoding="ascii"))
    return {
        "cpu_percent": calculate_cpu_percent(previous_cpu, current_cpu),
        "cpu_counters": current_cpu,
        "memory": memory,
        "temperature_c": read_temperature_celsius(sys_root),
    }



def read_gpu_status(sys_root="/sys", previous=None):
    """Read DRM GPU identity, engine busy counters and exposed memory metrics."""
    root = Path(sys_root)
    devices = []
    previous = previous or {}
    sample_time = time.monotonic_ns()
    for device_path in sorted(root.glob("class/drm/card[0-9]*/device")):
        card = device_path.parent.name
        try:
            vendor = (device_path / "vendor").read_text(encoding="ascii").strip().lower()
            device = (device_path / "device").read_text(encoding="ascii").strip().lower()
        except OSError:
            vendor = device = None
        try:
            driver = (device_path / "driver").resolve().name
        except OSError:
            driver = "inconnu"
        engines = {}
        for engine_path in sorted((device_path.parent / "engine").glob("*/busy")):
            try:
                busy_ns = int(engine_path.read_text(encoding="ascii").strip())
                if busy_ns < 0:
                    continue
                name = engine_path.parent.name
                old = previous.get(card, {}).get(name)
                utilization = None
                if old is not None:
                    old_busy, old_time = old
                    elapsed = sample_time - old_time
                    delta = busy_ns - old_busy
                    if elapsed > 0 and delta >= 0:
                        utilization = round(min(100.0, delta * 100.0 / elapsed), 1)
                engines[name] = {"busy_ns": busy_ns, "utilization_percent": utilization}
            except (OSError, ValueError):
                continue
        memory = {}
        for key, filename in (("vram_used_bytes", "mem_info_vram_used"),
                              ("gtt_used_bytes", "mem_info_gtt_used"),
                              ("gtt_total_bytes", "mem_info_gtt_total")):
            try:
                value = int((device_path / filename).read_text(encoding="ascii").strip())
                if value >= 0:
                    memory[key] = value
            except (OSError, ValueError):
                pass
        devices.append({"card": card, "vendor_id": vendor, "device_id": device,
                        "driver": driver, "engines": engines, "memory": memory})
    current = {
        item["card"]: {
            name: (engine["busy_ns"], sample_time)
            for name, engine in item["engines"].items()
        } for item in devices
    }
    return {"detected": bool(devices), "devices": devices, "next_sample": current,
            "engine_metrics_available": any(item["engines"] for item in devices)}



def _run_graphics_probe(command, args):
    executable = shutil.which(command)
    if not executable:
        return {"available": False, "reason": "outil absent", "output": ""}
    try:
        result = subprocess.run(
            [executable, *args], capture_output=True, text=True,
            timeout=2, check=False, env=os.environ.copy())
    except (OSError, subprocess.TimeoutExpired):
        return {"available": True, "reason": "sonde indisponible ou délai dépassé", "output": ""}
    output = (result.stdout or "") + "\\n" + (result.stderr or "")
    return {"available": result.returncode == 0, "reason": (
        "ok" if result.returncode == 0 else "sonde en échec"), "output": output}


def detect_graphics_renderers():
    """Identify active OpenGL/Vulkan renderers without changing graphics settings."""
    gl = _run_graphics_probe("glxinfo", ["-B"])
    vk = _run_graphics_probe("vulkaninfo", ["--summary"])

    def extract(output, prefixes):
        for line in output.splitlines():
            stripped = line.strip()
            for prefix in prefixes:
                if stripped.lower().startswith(prefix.lower()):
                    return stripped.split(":", 1)[-1].strip()
        return None

    gl_vendor = extract(gl["output"], ("OpenGL vendor string:",))
    gl_renderer = extract(gl["output"], ("OpenGL renderer string:",))
    gl_version = extract(gl["output"], ("OpenGL core profile version string:",
                                        "OpenGL version string:"))
    vk_device = extract(vk["output"], ("deviceName =", "GPU0:"))
    vk_driver = extract(vk["output"], ("driverName =",))
    software_tokens = ("llvmpipe", "softpipe", "swrast", "lavapipe", "swiftshader")
    gl_software = (any(token in (gl_renderer or "").lower() for token in software_tokens)
                   if gl_renderer else None)
    vk_software = (any(token in ((vk_device or "") + " " + (vk_driver or "")).lower()
                       for token in software_tokens)
                   if vk_device or vk_driver else None)
    return {
        "opengl": {"available": gl["available"], "reason": gl["reason"],
                   "vendor": gl_vendor, "renderer": gl_renderer, "version": gl_version,
                   "software_renderer": gl_software},
        "vulkan": {"available": vk["available"], "reason": vk["reason"],
                   "device": vk_device, "driver": vk_driver,
                   "software_renderer": vk_software},
    }


def format_mib(byte_count):
    """Format a non-negative byte count as MiB, or return an unavailable marker."""
    if not isinstance(byte_count, int) or byte_count < 0:
        return None
    return round(byte_count / (1024 * 1024))


def parse_process_stat(stat_text):
    """Parse PID, command name, parent PID, state and start time from /proc/PID/stat."""
    left = stat_text.find("(")
    right = stat_text.rfind(")")
    if left <= 0 or right <= left:
        raise ValueError("Entrée /proc/PID/stat invalide.")
    try:
        pid = int(stat_text[:left].strip())
        name = stat_text[left + 1:right]
        fields = stat_text[right + 1:].split()
        if len(fields) < 20:
            raise ValueError("Entrée de processus incomplète.")
        return {
            "pid": pid,
            "name": name,
            "state": fields[0],
            "ppid": int(fields[1]),
            "starttime": int(fields[19]),
        }
    except (ValueError, IndexError) as error:
        raise ValueError("Entrée de processus invalide.") from error


def read_process_snapshot(proc_root="/proc"):
    """Read a best-effort process table; disappearing/inaccessible PIDs are skipped."""
    snapshot = {}
    for entry in Path(proc_root).iterdir():
        if not entry.name.isdigit():
            continue
        try:
            process = parse_process_stat((entry / "stat").read_text(encoding="ascii"))
            if process["state"] != "Z":
                try:
                    process["name"] = (entry / "comm").read_text(encoding="utf-8").strip() or process["name"]
                except OSError:
                    pass
                try:
                    process["exe_name"] = Path(os.readlink(entry / "exe")).name
                except OSError:
                    process["exe_name"] = ""
                try:
                    raw_cmdline = (entry / "cmdline").read_bytes().split(b"\\x00", 1)[0]
                    process["cmdline_name"] = Path(os.fsdecode(raw_cmdline)).name if raw_cmdline else ""
                except OSError:
                    process["cmdline_name"] = ""
                try:
                    status_text = (entry / "status").read_text(encoding="ascii")
                    uid_line = next((line for line in status_text.splitlines() if line.startswith("Uid:")), "")
                    process["uid"] = int(uid_line.split()[1]) if uid_line else None
                except (OSError, ValueError, IndexError):
                    process["uid"] = None
                snapshot[process["pid"]] = process
        except (OSError, ValueError):
            continue
    return snapshot



def terminate_process_if_identity(pid, expected_starttime, proc_root="/proc",
                                  pidfd_open=None, pidfd_send_signal=None):
    """Send SIGTERM only to the verified root process, never to tracked descendants."""
    if not isinstance(pid, int) or pid <= 0 or not isinstance(expected_starttime, int):
        return "invalid-identity"
    pidfd_open = pidfd_open or getattr(os, "pidfd_open", None)
    pidfd_send_signal = pidfd_send_signal or getattr(signal, "pidfd_send_signal", None)
    if pidfd_open is None or pidfd_send_signal is None:
        return "unsupported"
    try:
        pidfd = pidfd_open(pid, 0)
    except ProcessLookupError:
        return "already-exited"
    except OSError:
        return "unavailable"
    try:
        stat_path = Path(proc_root) / str(pid) / "stat"
        try:
            current = parse_process_stat(stat_path.read_text(encoding="ascii"))
        except (OSError, ValueError):
            return "already-exited"
        if current["pid"] != pid or current["starttime"] != expected_starttime:
            return "identity-mismatch"
        try:
            pidfd_send_signal(pidfd, signal.SIGTERM, None, 0)
        except ProcessLookupError:
            return "already-exited"
        except OSError:
            return "signal-failed"
        return "signalled"
    finally:
        os.close(pidfd)


def collect_process_tree(snapshot, root_pid, known_processes=None):
    """Track descendants of a launched PID, retaining known children after reparenting."""
    tracked = {}
    known_processes = known_processes or {}
    for pid, starttime in known_processes.items():
        current = snapshot.get(pid)
        if current and current["starttime"] == starttime:
            tracked[pid] = starttime
    root = snapshot.get(int(root_pid)) if root_pid is not None else None
    if root:
        tracked[root["pid"]] = root["starttime"]

    changed = True
    while changed:
        changed = False
        parent_ids = set(tracked)
        for process in snapshot.values():
            if process["ppid"] in parent_ids and process["pid"] not in tracked:
                tracked[process["pid"]] = process["starttime"]
                changed = True

    details = [
        snapshot[pid] for pid, starttime in tracked.items()
        if pid in snapshot and snapshot[pid]["starttime"] == starttime
    ]
    details.sort(key=lambda item: item["pid"])
    return tracked, details



def match_profile_processes(processes, configured_names):
    """Return tracked processes matching configured executable basenames exactly."""
    wanted = {
        name.strip().casefold()
        for name in configured_names
        if isinstance(name, str) and name.strip()
    }
    if not wanted:
        return []
    matches = []
    for process in processes:
        candidates = {
            str(process.get(key, "")).strip().casefold()
            for key in ("name", "exe_name", "cmdline_name")
        }
        candidates.discard("")
        matched = sorted(candidates & wanted)
        if matched:
            item = dict(process)
            item["matched_name"] = matched[0]
            matches.append(item)
    return matches

def match_new_user_processes(snapshot, baseline, configured_names, uid):
    """Find exact-name processes absent from baseline and owned by the current user.

    This temporal candidate detector does not prove parentage or causation.
    """
    baseline = baseline or {}
    candidates = []
    for pid, process in snapshot.items():
        if process.get("uid") != uid:
            continue
        if baseline.get(pid) == process.get("starttime"):
            continue
        candidates.append(process)
    return match_profile_processes(candidates, configured_names)




def collect_game_window_pids(snapshot, tracked_processes, configured_names,
                             delegated_processes=None):
    """Return PIDs trusted for fullscreen focus, excluding launcher-only windows.

    A configured executable is trusted only while its PID/start-time pair is
    still present in the current snapshot. Its descendants are included to
    support games that delegate rendering to helper processes. Explicitly
    matched delegated processes are also accepted after the same validation.
    """
    tracked_processes = tracked_processes or {}
    delegated_processes = delegated_processes or {}
    tracked = {
        pid for pid, starttime in tracked_processes.items()
        if pid in snapshot and snapshot[pid].get("starttime") == starttime
    }
    delegated = {
        pid for pid, starttime in delegated_processes.items()
        if pid in snapshot and snapshot[pid].get("starttime") == starttime
    }
    tracked_details = [snapshot[pid] for pid in tracked]
    matched = match_profile_processes(tracked_details, configured_names)
    trusted = {item["pid"] for item in matched} | delegated
    changed = True
    while changed:
        changed = False
        for pid in tracked:
            if pid in trusted:
                continue
            if snapshot[pid].get("ppid") in trusted:
                trusted.add(pid)
                changed = True
    return trusted


def is_game_fullscreen_window(window_info, game_pids):
    """Match an X11 fullscreen active window only to a currently tracked game PID."""
    if not isinstance(window_info, dict) or window_info.get("fullscreen") is not True:
        return False
    pid = window_info.get("pid")
    return type(pid) is int and pid > 0 and pid in set(game_pids or ())


def read_active_window_info():
    """Read the active X11 window PID and EWMH fullscreen state; fail closed."""
    connection = None
    try:
        from Xlib import X, display
        connection = display.Display()
        root = connection.screen().root
        active_atom = connection.intern_atom("_NET_ACTIVE_WINDOW")
        active = root.get_full_property(active_atom, X.AnyPropertyType)
        if active is None or not len(active.value):
            return None
        window_id = int(active.value[0])
        if window_id == 0:
            return None
        window = connection.create_resource_object("window", window_id)
        pid_atom = connection.intern_atom("_NET_WM_PID")
        pid_property = window.get_full_property(pid_atom, X.AnyPropertyType)
        if pid_property is None or not len(pid_property.value):
            return None
        state_atom = connection.intern_atom("_NET_WM_STATE")
        state_property = window.get_full_property(state_atom, X.AnyPropertyType)
        fullscreen_atom = connection.intern_atom("_NET_WM_STATE_FULLSCREEN")
        states = set(int(value) for value in state_property.value) if state_property is not None else set()
        return {"pid": int(pid_property.value[0]), "fullscreen": fullscreen_atom in states}
    except Exception:
        return None
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass


class FullscreenNotificationFocus:
    """Drive reversible notification focus from trusted fullscreen game-window state."""

    def __init__(self, notification_focus, window_reader=None):
        self._notification_focus = notification_focus
        self._window_reader = window_reader or read_active_window_info
        self.active = False

    def update(self, game_pids):
        """Return a transition tuple, or None when the observed state is unchanged."""
        try:
            window_info = self._window_reader()
        except Exception:
            window_info = None
        should_be_active = is_game_fullscreen_window(window_info, game_pids)
        if should_be_active == self.active:
            return None
        if should_be_active:
            try:
                result = self._notification_focus.enable()
            except Exception as error:
                return ("enter-error", str(error))
            self.active = True
            return ("entered", result)
        result = self._notification_focus.restore()
        self.active = False
        return ("left", result)

    def stop(self):
        """End fullscreen tracking and restore any change made by this controller."""
        result = self._notification_focus.restore()
        self.active = False
        return result


class XfceNotificationFocus:
    """Opt-in, reversible XFCE Do Not Disturb control for one game session."""

    CHANNEL = "xfce4-notifyd"
    PROPERTY = "/do-not-disturb"

    def __init__(self, runner=subprocess.run, which=shutil.which):
        self._runner = runner
        self._which = which
        self._changed = False
        self._previous = None
        self._property_existed = False

    def _query(self):
        command = self._which("xfconf-query")
        if not command:
            raise RuntimeError("xfconf-query est indisponible dans cette session XFCE.")
        result = self._runner(
            [command, "-c", self.CHANNEL, "-p", self.PROPERTY],
            capture_output=True, text=True, check=False, timeout=3)
        if result.returncode != 0:
            return False, None
        output = (result.stdout or "").strip().casefold()
        if output.endswith('"true"') or output == "true":
            return True, True
        if output.endswith('"false"') or output == "false":
            return True, False
        raise RuntimeError("État Ne pas déranger XFCE illisible.")

    def _set(self, enabled):
        command = self._which("xfconf-query")
        if not command:
            raise RuntimeError("xfconf-query est indisponible dans cette session XFCE.")
        args = [command, "-c", self.CHANNEL, "-p", self.PROPERTY]
        if enabled is None:
            args.append("-r")
        else:
            if not self._property_existed and enabled:
                args.append("--create")
                args.extend(["-t", "bool"])
            args.extend(["-s", "true" if enabled else "false"])
        result = self._runner(
            args, capture_output=True, text=True, check=False, timeout=3)
        if result.returncode != 0:
            message = (result.stderr or result.stdout or "erreur xfconf").strip()
            raise RuntimeError("Impossible de modifier Ne pas déranger : " + message)

    def enable(self):
        """Enable DND only if it was off; leave pre-existing user DND untouched."""
        existed, previous = self._query()
        self._property_existed = existed
        self._previous = previous
        if existed and previous:
            self._changed = False
            return "already-enabled"
        self._set(True)
        self._changed = True
        return "enabled"

    def restore(self):
        """Restore our change, unless the user has since switched DND off."""
        if not self._changed:
            return "unchanged"
        try:
            existed, current = self._query()
        except (OSError, RuntimeError, subprocess.TimeoutExpired):
            return "not-restored"
        if not existed or current is not True:
            self._changed = False
            return "user-changed"
        try:
            self._set(self._previous if self._property_existed else None)
        except (OSError, RuntimeError, subprocess.TimeoutExpired):
            return "not-restored"
        self._changed = False
        return "restored"


def detect_performance_capabilities(sys_root="/sys", which=shutil.which,
                                     access=os.access, runner=subprocess.run):
    """Discover power-management interfaces without writing system settings."""
    root = Path(sys_root)
    cpus = []
    for governor_path in sorted(root.glob("devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor")):
        cpu_name = governor_path.parents[1].name
        try:
            current = governor_path.read_text(encoding="ascii").strip()
        except OSError:
            current = None
        available_path = governor_path.with_name("scaling_available_governors")
        try:
            available = available_path.read_text(encoding="ascii").split()
        except OSError:
            available = []
        cpus.append({
            "cpu": cpu_name,
            "current": current,
            "available": available,
            "writable": bool(access(governor_path, os.W_OK)),
        })

    powerprofilesctl = which("powerprofilesctl")
    power_profile = {"available": powerprofilesctl is not None, "current": None}
    if powerprofilesctl:
        try:
            result = runner(
                [powerprofilesctl, "get"], capture_output=True, text=True,
                timeout=2, check=False)
            if result.returncode == 0:
                value = (result.stdout or "").strip()
                power_profile["current"] = value[:64] if value else None
        except (OSError, subprocess.SubprocessError):
            pass

    gamemoderun = which("gamemoderun")
    gamemoded = which("gamemoded")
    if powerprofilesctl:
        backend = "power-profiles-daemon"
    elif cpus:
        backend = "cpufreq"
    else:
        backend = None

    return {
        "cpufreq": cpus,
        "power_profiles": power_profile,
        "gamemode": {
            "available": gamemoderun is not None,
            "daemon_binary_available": gamemoded is not None,
        },
        "selected_backend": backend,
        "advisory_only": True,
    }


def build_performance_plan(profile_id, capabilities):
    """Describe possible future actions; this function never applies them."""
    if profile_id not in PERFORMANCE_PROFILES:
        raise ValueError("Profil de performances inconnu.")
    capabilities = capabilities if isinstance(capabilities, dict) else {}
    backend = capabilities.get("selected_backend")
    actions = []
    warnings = []
    if backend == "power-profiles-daemon":
        power_profiles = capabilities.get("power_profiles", {})
        current = power_profiles.get("current")
        if power_profiles.get("available") and current is not None:
            target = {"balanced": "balanced", "performance": "performance",
                      "economy": "power-saver"}[profile_id]
            actions.append({
                "backend": backend, "operation": "select-profile",
                "target": target, "requires_confirmation": True,
            })
        else:
            warnings.append("Power Profiles Daemon présent mais état actif non vérifié ; aucune action proposée.")
    elif backend == "cpufreq":
        cpus = capabilities.get("cpufreq", [])
        governor = {"balanced": "schedutil", "performance": "performance",
                    "economy": "powersave"}[profile_id]
        if not cpus:
            warnings.append("Aucune interface cpufreq détectée.")
        elif any(not cpu.get("writable") for cpu in cpus):
            warnings.append("Au moins une interface CPU n’est pas accessible en écriture ; application globale refusée.")
        elif any(governor not in cpu.get("available", []) for cpu in cpus):
            warnings.append("Le gouverneur demandé n’est pas disponible sur tous les CPU ; application globale refusée.")
        else:
            actions.append({
                "backend": backend, "operation": "select-governor",
                "target": governor,
                "cpus": [cpu["cpu"] for cpu in cpus],
                "requires_confirmation": True,
            })
    else:
        warnings.append("Aucune interface de gestion des performances détectée.")
    if capabilities.get("power_profiles", {}).get("available") and backend == "cpufreq":
        warnings.append("Gestionnaire énergétique détecté : éviter tout pilotage cpufreq concurrent.")
    return {
        "profile": profile_id, "actions": actions, "warnings": warnings,
        "apply_supported": False, "advisory_only": True,
    }


PERFORMANCE_GOVERNORS = {"performance", "powersave", "schedutil", "ondemand",
                         "conservative", "userspace"}


def performance_state_path_from_env(env=None):
    env = os.environ if env is None else env
    base = env.get("XDG_STATE_HOME") or str(
        Path(env.get("HOME", str(Path.home()))) / ".local" / "state")
    return str(Path(base) / "phoenix-os" / "gaming-mode-performance.json")


class CpuGovernorSession:
    """Apply a user-confirmed cpufreq governor and restore it conservatively."""

    def __init__(self, state_path, sys_root="/sys", access=os.access, which=shutil.which):
        self.state_path = Path(state_path)
        self.sys_root = Path(sys_root)
        self.access = access
        self.which = which

    def _governor_path(self, cpu):
        if not isinstance(cpu, str) or not re.fullmatch(r"cpu[0-9]+", cpu):
            raise ValueError("Identifiant CPU invalide.")
        return self.sys_root / "devices/system/cpu" / cpu / "cpufreq" / "scaling_governor"

    def _write_state(self, state):
        self.state_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, temporary = tempfile.mkstemp(
            prefix=".phoenix-performance-", dir=self.state_path.parent, text=True)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(state, handle, ensure_ascii=True, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.state_path)
            try:
                os.chmod(self.state_path, 0o600)
            except OSError:
                pass
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass

    def has_pending_session(self):
        return self.state_path.exists()


    def inspect_pending_session(self):
        """Inspect a saved transaction without changing CPU settings or state files."""
        if not self.state_path.exists():
            return {"status": "none", "entries": [], "restorable": 0,
                    "already_original": 0, "conflicts": []}
        try:
            state = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {"status": "invalid", "entries": [], "restorable": 0,
                    "already_original": 0, "conflicts": []}
        if (not isinstance(state, dict) or state.get("version") != 1
                or state.get("backend") != "cpufreq"
                or not isinstance(state.get("entries"), list)
                or not state["entries"]):
            return {"status": "invalid", "entries": [], "restorable": 0,
                    "already_original": 0, "conflicts": []}
        inspected, conflicts = [], []
        restorable = already_original = 0
        for entry in state["entries"]:
            if not isinstance(entry, dict):
                conflicts.append("entrée-invalide")
                continue
            cpu, original, target = entry.get("cpu"), entry.get("original"), entry.get("target")
            if (not isinstance(original, str) or not isinstance(target, str)
                    or original not in PERFORMANCE_GOVERNORS
                    or target not in PERFORMANCE_GOVERNORS):
                conflicts.append(str(cpu))
                continue
            try:
                current = self._governor_path(cpu).read_text(encoding="ascii").strip()
            except (OSError, ValueError):
                conflicts.append(str(cpu))
                inspected.append({"cpu": str(cpu), "state": "unavailable"})
                continue
            if current == target:
                restorable += 1
                item_state = "phoenix-value"
            elif current == original:
                already_original += 1
                item_state = "already-original"
            else:
                conflicts.append(cpu)
                item_state = "external-change"
            inspected.append({"cpu": cpu, "state": item_state})
        status = ("needs-review" if conflicts else
                  "recovery-available" if restorable else "already-restored")
        return {"status": status, "entries": inspected,
                "restorable": restorable, "already_original": already_original,
                "conflicts": conflicts}

    def apply(self, profile_id):
        if profile_id not in PERFORMANCE_PROFILES:
            raise ValueError("Profil de performances inconnu.")
        if self.has_pending_session():
            raise RuntimeError("Une session de performances précédente doit d’abord être restaurée.")
        capabilities = detect_performance_capabilities(
            str(self.sys_root), access=self.access, which=self.which)
        if capabilities.get("selected_backend") != "cpufreq":
            raise RuntimeError("Application indisponible : seul le backend cpufreq est pris en charge ici.")
        plan = build_performance_plan(profile_id, capabilities)
        if not plan["actions"]:
            raise RuntimeError("Aucun gouverneur compatible et accessible pour ce profil.")
        action = plan["actions"][0]
        if action.get("backend") != "cpufreq" or action.get("operation") != "select-governor":
            raise RuntimeError("Plan de performances non pris en charge.")
        target = action.get("target")
        if target not in PERFORMANCE_GOVERNORS:
            raise RuntimeError("Gouverneur cible non autorisé.")
        entries = []
        for cpu in action.get("cpus", []):
            path = self._governor_path(cpu)
            available_path = path.with_name("scaling_available_governors")
            if not path.is_file() or not available_path.is_file():
                raise RuntimeError("Interface cpufreq disparue pendant la vérification.")
            if not self.access(path, os.W_OK):
                raise PermissionError("Écriture cpufreq non autorisée pour " + cpu + ".")
            available = available_path.read_text(encoding="ascii").split()
            if target not in available:
                continue
            original = path.read_text(encoding="ascii").strip()
            if original not in available or original not in PERFORMANCE_GOVERNORS:
                raise RuntimeError("Gouverneur actuel non reconnu pour " + cpu + ".")
            if original != target:
                entries.append({
                    "cpu": cpu, "original": original, "target": target,
                })
        if not entries:
            return {"status": "unchanged", "restored": 0, "conflicts": []}

        state = {"version": 1, "status": "prepared", "profile": profile_id,
                 "backend": "cpufreq", "entries": entries}
        self._write_state(state)
        applied = []
        try:
            for entry in entries:
                path = self._governor_path(entry["cpu"])
                if path.read_text(encoding="ascii").strip() != entry["original"]:
                    raise RuntimeError("Le gouverneur de " + entry["cpu"] +
                                       " a changé avant application ; opération annulée.")
                path.write_text(entry["target"] + "\n", encoding="ascii")
                if path.read_text(encoding="ascii").strip() != entry["target"]:
                    raise RuntimeError("La vérification après écriture a échoué pour " + entry["cpu"] + ".")
                applied.append(entry)
            state["status"] = "active"
            self._write_state(state)
            return {"status": "active", "applied": len(applied), "conflicts": []}
        except Exception:
            # Roll back only values that still equal Phoenix's requested target.
            conflicts = []
            for entry in reversed(entries):
                path = self._governor_path(entry["cpu"])
                try:
                    current = path.read_text(encoding="ascii").strip()
                    if current == entry["target"]:
                        path.write_text(entry["original"] + "\n", encoding="ascii")
                    elif current != entry["original"]:
                        conflicts.append(entry["cpu"])
                except OSError:
                    conflicts.append(entry["cpu"])
            state["status"] = "needs-review" if conflicts else "rolled-back"
            state["conflicts"] = conflicts
            self._write_state(state)
            if not conflicts:
                self.state_path.unlink(missing_ok=True)
            raise

    def restore(self):
        if not self.state_path.is_file():
            return {"status": "nothing-to-restore", "restored": 0, "conflicts": []}
        try:
            state = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise RuntimeError("État de restauration illisible ; fichier conservé.") from error
        if (not isinstance(state, dict) or state.get("version") != 1
                or state.get("backend") != "cpufreq"
                or not isinstance(state.get("entries"), list)):
            raise RuntimeError("État de restauration non reconnu ; fichier conservé.")
        restored = 0
        conflicts = []
        for entry in reversed(state["entries"]):
            if not isinstance(entry, dict):
                conflicts.append("entrée-invalide")
                continue
            cpu = entry.get("cpu")
            original = entry.get("original")
            target = entry.get("target")
            if (original not in PERFORMANCE_GOVERNORS or
                    target not in PERFORMANCE_GOVERNORS):
                conflicts.append(str(cpu))
                continue
            path = self._governor_path(cpu)
            try:
                current = path.read_text(encoding="ascii").strip()
                if current == target:
                    if not self.access(path, os.W_OK):
                        conflicts.append(cpu)
                        continue
                    path.write_text(original + "\n", encoding="ascii")
                    if path.read_text(encoding="ascii").strip() != original:
                        conflicts.append(cpu)
                    else:
                        restored += 1
                elif current == original:
                    # Already restored (e.g. interrupted rollback).
                    continue
                else:
                    # A user or another service changed it; never overwrite that choice.
                    conflicts.append(cpu)
            except OSError:
                conflicts.append(cpu)
        if conflicts:
            state["status"] = "needs-review"
            state["conflicts"] = conflicts
            self._write_state(state)
            return {"status": "needs-review", "restored": restored,
                    "conflicts": conflicts}
        self.state_path.unlink(missing_ok=True)
        return {"status": "restored", "restored": restored, "conflicts": []}
