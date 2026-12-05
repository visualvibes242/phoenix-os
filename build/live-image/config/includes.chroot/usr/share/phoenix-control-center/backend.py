"""Network, Bluetooth and audio adapters for Phoenix Control Center.

System radio controls use native D-Bus APIs as the logged-in user.
Audio controls use the user's PulseAudio-compatible pactl interface.
No shell or root helper is used.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

from gi.repository import Gio, GLib


DBUS_TIMEOUT_MS = 3000
PACTL_TIMEOUT_SECONDS = 3
NM_SERVICE = "org.freedesktop.NetworkManager"
NM_PATH = "/org/freedesktop/NetworkManager"
NM_INTERFACE = "org.freedesktop.NetworkManager"
BLUEZ_SERVICE = "org.bluez"
PROPERTIES_INTERFACE = "org.freedesktop.DBus.Properties"
XFCONF_QUERY = "xfconf-query"
NOTIFYD_CHANNEL = "xfce4-notifyd"
NOTIFYD_DND_PROPERTY = "/do-not-disturb"



def read_do_not_disturb():
    """Read XFCE Notify Daemon's DND setting without creating it."""
    try:
        result = subprocess.run(
            [XFCONF_QUERY, "-c", NOTIFYD_CHANNEL, "-p", NOTIFYD_DND_PROPERTY],
            check=False, capture_output=True, text=True, timeout=2,
        )
        if result.returncode != 0:
            # A missing property means DND is not enabled yet.
            if "property" in (result.stderr or "").lower() and (
                "does not exist" in result.stderr.lower()
                or "not found" in result.stderr.lower()
            ):
                return {"ok": True, "enabled": False, "initialized": False}
            return {"ok": False, "error": result.stderr.strip() or "Unable to read XFCE notification settings."}
        value = result.stdout.strip().lower()
        if value not in {"true", "false"}:
            return {"ok": False, "error": f"Unexpected Do Not Disturb value: {value!r}"}
        return {"ok": True, "enabled": value == "true", "initialized": True}
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as error:
        return {"ok": False, "error": str(error)}


def set_do_not_disturb(enabled):
    """Set XFCE Notify Daemon DND as the current user; never elevate privileges."""
    try:
        current = read_do_not_disturb()
        if not current.get("ok"):
            return current
        arguments = [
            XFCONF_QUERY, "-c", NOTIFYD_CHANNEL, "-p", NOTIFYD_DND_PROPERTY,
        ]
        if not current.get("initialized"):
            arguments.extend(["--create", "--type", "bool"])
        arguments.extend(["--set", "true" if enabled else "false"])
        result = subprocess.run(
            arguments, check=False, capture_output=True, text=True, timeout=2,
        )
        if result.returncode != 0:
            return {"ok": False, "error": result.stderr.strip() or "Unable to update Do Not Disturb."}
        return read_do_not_disturb()
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as error:
        return {"ok": False, "error": str(error)}


def _variant_value(value):
    while isinstance(value, GLib.Variant):
        value = value.unpack()
    if isinstance(value, dict):
        return {key: _variant_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(_variant_value(item) for item in value)
    return value


def _system_bus():
    return Gio.bus_get_sync(Gio.BusType.SYSTEM, None)


def _get_dbus_property(bus, service, path, interface, name):
    reply = bus.call_sync(
        service, path, PROPERTIES_INTERFACE, "Get",
        GLib.Variant("(ss)", (interface, name)),
        GLib.VariantType.new("(v)"), Gio.DBusCallFlags.NONE,
        DBUS_TIMEOUT_MS, None,
    )
    return _variant_value(reply.get_child_value(0))


def _set_dbus_boolean(bus, service, path, interface, name, enabled):
    value = GLib.Variant("b", bool(enabled))
    bus.call_sync(
        service, path, PROPERTIES_INTERFACE, "Set",
        GLib.Variant("(ssv)", (interface, name, value)),
        GLib.VariantType.new("()"), Gio.DBusCallFlags.NONE,
        DBUS_TIMEOUT_MS, None,
    )


def read_network_status():
    try:
        bus = _system_bus()
        state = _get_dbus_property(
            bus, NM_SERVICE, NM_PATH, NM_INTERFACE, "State"
        )
        wifi = _get_dbus_property(
            bus, NM_SERVICE, NM_PATH, NM_INTERFACE, "WirelessEnabled"
        )
        hardware_wifi = _get_dbus_property(
            bus, NM_SERVICE, NM_PATH, NM_INTERFACE, "WirelessHardwareEnabled"
        )
        labels = {
            0: "Unknown", 10: "Sleeping", 20: "Disconnected",
            30: "Disconnecting", 40: "Connecting",
            50: "Connected locally", 60: "Connected to site",
            70: "Connected globally",
        }
        return {
            "ok": True,
            "state": labels.get(int(state), f"State {state}"),
            "wifi_enabled": bool(wifi),
            "wifi_hardware": bool(hardware_wifi),
        }
    except (GLib.Error, OSError, TypeError, ValueError) as error:
        return {"ok": False, "error": str(error)}


def set_wifi_enabled(enabled):
    """Ask NetworkManager to toggle its Wi-Fi radio; policy may deny it."""
    try:
        bus = _system_bus()
        hardware = _get_dbus_property(
            bus, NM_SERVICE, NM_PATH, NM_INTERFACE, "WirelessHardwareEnabled"
        )
        if enabled and not hardware:
            return {"ok": False, "error": "Wi-Fi is blocked by the hardware switch."}
        _set_dbus_boolean(
            bus, NM_SERVICE, NM_PATH, NM_INTERFACE, "WirelessEnabled", enabled
        )
        return {"ok": True}
    except (GLib.Error, OSError, TypeError, ValueError) as error:
        return {"ok": False, "error": str(error)}


def _read_bluez_adapters(bus):
    reply = bus.call_sync(
        BLUEZ_SERVICE, "/", "org.freedesktop.DBus.ObjectManager",
        "GetManagedObjects", None,
        GLib.VariantType.new("(a{oa{sa{sv}}})"),
        Gio.DBusCallFlags.NONE, DBUS_TIMEOUT_MS, None,
    )
    objects = _variant_value(reply.get_child_value(0))
    adapters = []
    for object_path, interfaces in objects.items():
        adapter = interfaces.get("org.bluez.Adapter1")
        if adapter is not None:
            adapters.append({
                "path": object_path,
                "powered": bool(adapter.get("Powered", False)),
                "address": adapter.get("Address", ""),
                "alias": adapter.get("Alias", ""),
            })
    return adapters


def read_bluetooth_status():
    try:
        adapters = _read_bluez_adapters(_system_bus())
        if not adapters:
            return {"ok": True, "adapters": [], "summary": "No Bluetooth adapter detected"}
        powered = sum(1 for adapter in adapters if adapter["powered"])
        return {
            "ok": True,
            "adapters": adapters,
            "summary": f"{powered}/{len(adapters)} adapter(s) powered on",
        }
    except (GLib.Error, OSError, TypeError, ValueError, AttributeError) as error:
        return {"ok": False, "error": str(error)}


def set_bluetooth_enabled(adapter_path, enabled):
    """Toggle one explicitly selected BlueZ adapter; policy may deny it."""
    if not isinstance(adapter_path, str) or not adapter_path.startswith("/org/bluez/"):
        return {"ok": False, "error": "Invalid Bluetooth adapter path."}
    try:
        bus = _system_bus()
        _set_dbus_boolean(
            bus, BLUEZ_SERVICE, adapter_path,
            "org.bluez.Adapter1", "Powered", enabled,
        )
        return {"ok": True}
    except (GLib.Error, OSError, TypeError, ValueError) as error:
        return {"ok": False, "error": str(error)}


def _run_pactl(*arguments):
    result = subprocess.run(
        ["pactl", *arguments], check=False, capture_output=True,
        text=True, timeout=PACTL_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "pactl returned an error")
    return result.stdout.strip()


def _pactl_json(*arguments):
    output = _run_pactl("-f", "json", *arguments)
    try:
        return json.loads(output)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Invalid pactl JSON output: {error}") from error


def _volume_percent(item):
    volume = item.get("volume", {})
    values = []
    if isinstance(volume, dict):
        for channel in volume.values():
            if isinstance(channel, dict):
                text_value = channel.get("value_percent", "")
                match = re.search(r"(\d+(?:\.\d+)?)%", str(text_value))
                if match:
                    values.append(float(match.group(1)))
    if not values:
        return 0
    return round(sum(values) / len(values))


def _audio_device(item):
    return {
        "name": str(item.get("name", "")),
        "description": str(item.get("description") or item.get("name") or "Audio device"),
        "mute": bool(item.get("mute", False)),
        "volume": _volume_percent(item),
    }


def read_audio_status():
    """Read output, input and per-application playback streams."""
    try:
        info = _run_pactl("info")
        server_name = "Audio server detected"
        for line in info.splitlines():
            if line.lower().startswith("server name:"):
                server_name = line.split(":", 1)[1].strip()
                break

        sinks = [_audio_device(item) for item in _pactl_json("list", "sinks")]
        sources = [
            _audio_device(item)
            for item in _pactl_json("list", "sources")
            if not item.get("monitor_of_sink")
        ]
        sink_inputs = _pactl_json("list", "sink-inputs")
        applications = []
        for item in sink_inputs:
            properties = item.get("properties", {})
            app_name = (
                properties.get("application.name")
                or properties.get("media.name")
                or f"Application {item.get('index', '?')}"
            )
            applications.append({
                "index": int(item.get("index", -1)),
                "name": str(app_name),
                "volume": _volume_percent(item),
                "mute": bool(item.get("mute", False)),
            })

        try:
            default_sink = _run_pactl("get-default-sink")
        except RuntimeError:
            default_sink = ""
        try:
            default_source = _run_pactl("get-default-source")
        except RuntimeError:
            default_source = ""

        return {
            "ok": True,
            "server": server_name,
            "sinks": sinks,
            "sources": sources,
            "applications": applications,
            "default_sink": default_sink,
            "default_source": default_source,
        }
    except (
        FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError,
        TypeError, ValueError,
    ) as error:
        return {"ok": False, "error": str(error)}


def _valid_percent(value):
    try:
        return max(0, min(100, round(float(value))))
    except (TypeError, ValueError):
        raise ValueError("Volume must be a number between 0 and 100.")


def set_output_volume(percent):
    try:
        _run_pactl("set-sink-volume", "@DEFAULT_SINK@", f"{_valid_percent(percent)}%")
        return {"ok": True}
    except (FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError, ValueError) as error:
        return {"ok": False, "error": str(error)}


def set_output_mute(muted):
    try:
        _run_pactl("set-sink-mute", "@DEFAULT_SINK@", "1" if muted else "0")
        return {"ok": True}
    except (FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError) as error:
        return {"ok": False, "error": str(error)}


def set_default_output(name):
    if not isinstance(name, str) or not name or name.startswith("-"):
        return {"ok": False, "error": "Invalid output device name."}
    try:
        known = {item["name"] for item in _pactl_json("list", "sinks")}
        if name not in known:
            return {"ok": False, "error": "The selected output is no longer available."}
        _run_pactl("set-default-sink", name)
        return {"ok": True}
    except (FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError) as error:
        return {"ok": False, "error": str(error)}


def set_input_volume(percent):
    try:
        _run_pactl("set-source-volume", "@DEFAULT_SOURCE@", f"{_valid_percent(percent)}%")
        return {"ok": True}
    except (FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError, ValueError) as error:
        return {"ok": False, "error": str(error)}


def set_input_mute(muted):
    try:
        _run_pactl("set-source-mute", "@DEFAULT_SOURCE@", "1" if muted else "0")
        return {"ok": True}
    except (FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError) as error:
        return {"ok": False, "error": str(error)}


def set_default_input(name):
    if not isinstance(name, str) or not name or name.startswith("-"):
        return {"ok": False, "error": "Invalid input device name."}
    try:
        known = {
            item["name"] for item in _pactl_json("list", "sources")
            if not item.get("monitor_of_sink")
        }
        if name not in known:
            return {"ok": False, "error": "The selected input is no longer available."}
        _run_pactl("set-default-source", name)
        return {"ok": True}
    except (FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError) as error:
        return {"ok": False, "error": str(error)}


def set_application_volume(index, percent):
    try:
        stream_ids = {
            int(item.get("index", -1))
            for item in _pactl_json("list", "sink-inputs")
        }
        stream_id = int(index)
        if stream_id not in stream_ids:
            return {"ok": False, "error": "This application audio stream is no longer available."}
        _run_pactl("set-sink-input-volume", str(stream_id), f"{_valid_percent(percent)}%")
        return {"ok": True}
    except (
        FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError,
        TypeError, ValueError,
    ) as error:
        return {"ok": False, "error": str(error)}


def set_application_mute(index, muted):
    try:
        stream_ids = {
            int(item.get("index", -1))
            for item in _pactl_json("list", "sink-inputs")
        }
        stream_id = int(index)
        if stream_id not in stream_ids:
            return {"ok": False, "error": "This application audio stream is no longer available."}
        _run_pactl("set-sink-input-mute", str(stream_id), "1" if muted else "0")
        return {"ok": True}
    except (
        FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError,
        TypeError, ValueError,
    ) as error:
        return {"ok": False, "error": str(error)}


DISPLAY_COMMAND_TIMEOUT_SECONDS = 3


def read_display_status():
    """Read connected X11 displays and backlight levels without changing them."""
    try:
        result = subprocess.run(
            ["xrandr", "--query"], check=False, capture_output=True,
            text=True, timeout=DISPLAY_COMMAND_TIMEOUT_SECONDS,
        )
        if result.returncode != 0:
            message = result.stderr.strip() or "xrandr returned an error"
            return {"ok": False, "error": message, "outputs": [], "backlights": []}

        outputs = []
        current = None
        for line in result.stdout.splitlines():
            header = re.match(
                r"^(\S+)\s+connected(?:\s+(primary))?(?:\s+(\d+x\d+\+\d+\+\d+))?",
                line,
            )
            if header:
                if current is not None:
                    outputs.append(current)
                geometry = header.group(3) or ""
                mode_match = re.match(r"(\d+x\d+)\+(\d+)\+(\d+)", geometry)
                current = {
                    "name": header.group(1),
                    "primary": bool(header.group(2)),
                    "geometry": geometry or "No active mode",
                    "current_mode": mode_match.group(1) if mode_match else "",
                    "position": (
                        f"{mode_match.group(2)}, {mode_match.group(3)}"
                        if mode_match else ""
                    ),
                    "position_arg": (
                        f"{mode_match.group(2)}x{mode_match.group(3)}"
                        if mode_match else ""
                    ),
                    "rotation": (
                        re.search(r"\((normal|left|right|inverted)\b", line).group(1)
                        if re.search(r"\((normal|left|right|inverted)\b", line)
                        else "normal"
                    ),
                    "current_refresh": None,
                    "modes": [],
                }
                continue

            if current is None:
                continue
            mode_line = re.match(r"^\s+(\d+x\d+)\s+(.+)$", line)
            if not mode_line:
                continue
            flags = mode_line.group(2).split()
            rates = []
            for token in flags:
                rate_match = re.fullmatch(r"(\d+(?:\.\d+)?)([*+]*)", token)
                if rate_match:
                    rates.append({
                        "hz": float(rate_match.group(1)),
                        "current": "*" in rate_match.group(2),
                        "preferred": "+" in rate_match.group(2),
                    })
            current["modes"].append({
                "resolution": mode_line.group(1),
                "refresh_rates": rates,
            })
            for rate in rates:
                if rate["current"]:
                    current["current_refresh"] = rate["hz"]

        if current is not None:
            outputs.append(current)

        backlights = []
        backlight_root = "/sys/class/backlight"
        try:
            import os
            for entry in sorted(os.listdir(backlight_root)):
                device_path = os.path.join(backlight_root, entry)
                try:
                    with open(os.path.join(device_path, "brightness"), encoding="ascii") as handle:
                        current_value = int(handle.read().strip())
                    with open(os.path.join(device_path, "max_brightness"), encoding="ascii") as handle:
                        maximum = int(handle.read().strip())
                    if maximum > 0:
                        brightness_path = os.path.join(device_path, "brightness")
                        backlights.append({
                            "name": entry,
                            "current": current_value,
                            "maximum": maximum,
                            "percent": round(current_value * 100 / maximum),
                            "writable": os.access(brightness_path, os.W_OK),
                            "tool_available": shutil.which("brightnessctl") is not None,
                        })
                except (OSError, ValueError):
                    continue
        except OSError:
            pass

        return {
            "ok": True,
            "session": "X11 / RandR",
            "outputs": outputs,
            "backlights": backlights,
        }
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError, ValueError) as error:
        return {"ok": False, "error": str(error), "outputs": [], "backlights": []}



def analyze_screen_crop(output_name, crop_width, crop_height, offset_x=0, offset_y=0):
    """Validate a proposed desktop crop rectangle without changing XRandR state."""
    if not isinstance(output_name, str) or not output_name:
        return {"ok": False, "error": "Select a connected display first."}
    try:
        width, height = int(crop_width), int(crop_height)
        x, y = int(offset_x), int(offset_y)
    except (TypeError, ValueError):
        return {"ok": False, "error": "Width, height and offsets must be whole numbers."}
    if width <= 0 or height <= 0 or x < 0 or y < 0:
        return {"ok": False, "error": "Width and height must be positive; offsets cannot be negative."}
    status = read_display_status()
    if not status.get("ok"):
        return {"ok": False, "error": status.get("error", "Display inventory unavailable.")}
    output = next((item for item in status["outputs"] if item["name"] == output_name), None)
    if output is None:
        return {"ok": False, "error": "The selected display is no longer connected."}
    match = re.fullmatch(r"(\d+)x(\d+)", output.get("current_mode", ""))
    if not match:
        return {"ok": False, "error": "The selected display has no active mode."}
    native_width, native_height = int(match.group(1)), int(match.group(2))
    if output.get("rotation") in {"left", "right"}:
        native_width, native_height = native_height, native_width
    if x + width > native_width or y + height > native_height:
        return {"ok": False, "error": f"The rectangle exceeds the current display bounds ({native_width} × {native_height}).", "display_width": native_width, "display_height": native_height}
    retained = (width * height) / (native_width * native_height) * 100
    return {
        "ok": True, "output": output_name,
        "display_width": native_width, "display_height": native_height,
        "x": x, "y": y, "width": width, "height": height,
        "right_remaining": native_width - (x + width),
        "bottom_remaining": native_height - (y + height),
        "retained_percent": round(retained, 1),
        "applied": False,
        "message": "Geometry validated only. No display setting was changed.",
    }


BACKLIGHT_MIN_PERCENT = 5
BACKLIGHT_MAX_PERCENT = 100
BACKLIGHT_TIMEOUT_SECONDS = 3


def set_backlight_percent(device_name, percent):
    """Set one detected backlight as the logged-in user, without privilege escalation."""
    if not isinstance(device_name, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]+", device_name):
        return {"ok": False, "error": "Invalid backlight device name."}
    try:
        value = int(round(float(percent)))
    except (TypeError, ValueError):
        return {"ok": False, "error": "Brightness must be a number between 5 and 100."}
    if not BACKLIGHT_MIN_PERCENT <= value <= BACKLIGHT_MAX_PERCENT:
        return {"ok": False, "error": "Brightness must stay between 5% and 100%."}
    device_path = os.path.join("/sys/class/backlight", device_name)
    brightness_path = os.path.join(device_path, "brightness")
    try:
        if not os.path.isdir(device_path) or not os.path.isfile(brightness_path):
            return {"ok": False, "error": "The selected backlight is no longer available."}
        if not os.access(brightness_path, os.W_OK):
            return {"ok": False, "error": "This session does not have permission to change this backlight. No privileged action was attempted."}
        executable = shutil.which("brightnessctl")
        if not executable:
            return {"ok": False, "error": "brightnessctl is not installed."}
        result = subprocess.run(
            [executable, "-d", device_name, "set", f"{value}%"],
            check=False, capture_output=True, text=True,
            timeout=BACKLIGHT_TIMEOUT_SECONDS,
        )
        if result.returncode != 0:
            message = result.stderr.strip() or result.stdout.strip() or "brightnessctl returned an error"
            return {"ok": False, "error": message}
        with open(brightness_path, encoding="ascii") as handle:
            current = int(handle.read().strip())
        with open(os.path.join(device_path, "max_brightness"), encoding="ascii") as handle:
            maximum = int(handle.read().strip())
        if maximum <= 0:
            return {"ok": False, "error": "The backlight reported an invalid maximum value."}
        return {"ok": True, "percent": round(current * 100 / maximum), "current": current, "maximum": maximum}
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError, ValueError) as error:
        return {"ok": False, "error": str(error)}


DISPLAY_CHANGE_TIMEOUT_SECONDS = 15
DISPLAY_ROTATIONS = {"normal", "left", "right", "inverted"}


def begin_display_change(output_name, resolution, refresh_rate, rotation):
    """Apply one validated RandR mode/rotation with an independent timed rollback."""
    try:
        if rotation not in DISPLAY_ROTATIONS:
            return {"ok": False, "error": "Unsupported display orientation."}
        if not isinstance(output_name, str) or not output_name:
            return {"ok": False, "error": "Invalid display output."}

        status = read_display_status()
        if not status.get("ok"):
            return {"ok": False, "error": status.get("error", "Display inventory unavailable.")}
        output = next(
            (item for item in status["outputs"] if item["name"] == output_name),
            None,
        )
        if output is None:
            return {"ok": False, "error": "The selected display is no longer connected."}
        if not output.get("current_mode") or not output.get("position_arg"):
            return {"ok": False, "error": "The current display layout cannot be safely restored."}

        mode = next(
            (item for item in output["modes"] if item["resolution"] == resolution),
            None,
        )
        if mode is None:
            return {"ok": False, "error": "The selected resolution is not available on this display."}

        selected_rate = None
        if refresh_rate is not None:
            try:
                selected_rate = float(refresh_rate)
            except (TypeError, ValueError):
                return {"ok": False, "error": "Invalid refresh rate."}
            if not any(abs(rate["hz"] - selected_rate) < 0.02 for rate in mode["refresh_rates"]):
                return {"ok": False, "error": "The selected refresh rate is not available for this resolution."}

        if (
            output["current_mode"] == resolution
            and output.get("rotation", "normal") == rotation
            and (
                selected_rate is None
                or output.get("current_refresh") is not None
                and abs(output["current_refresh"] - selected_rate) < 0.02
            )
        ):
            return {"ok": True, "unchanged": True}

        restore_argv = [
            "xrandr", "--output", output_name,
            "--mode", output["current_mode"],
            "--pos", output["position_arg"],
            "--rotate", output.get("rotation", "normal"),
        ]
        if output.get("current_refresh") is not None:
            restore_argv.extend(["--rate", str(output["current_refresh"])])
        if output.get("primary"):
            restore_argv.append("--primary")

        token = uuid.uuid4().hex
        runtime_dir = os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()
        state_path = os.path.join(runtime_dir, f"phoenix-display-{token}.json")
        decision_path = os.path.join(runtime_dir, f"phoenix-display-{token}.decision")
        result_path = os.path.join(runtime_dir, f"phoenix-display-{token}.result")
        ready_path = os.path.join(runtime_dir, f"phoenix-display-{token}.ready")
        deadline = time.time() + DISPLAY_CHANGE_TIMEOUT_SECONDS
        state = {
            "restore_argv": restore_argv,
            "decision_path": decision_path,
            "result_path": result_path,
            "ready_path": ready_path,
            "deadline": deadline,
        }

        descriptor = os.open(state_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(state, handle)

        helper_path = os.path.join(os.path.dirname(__file__), "display-rollback.py")
        if not os.path.isfile(helper_path):
            os.unlink(state_path)
            return {"ok": False, "error": "The automatic rollback helper is missing; no display change was applied."}
        try:
            helper = subprocess.Popen(
                [sys.executable, helper_path, state_path],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                start_new_session=True,
            )
        except (OSError, subprocess.SubprocessError):
            for path in (state_path, decision_path, result_path, ready_path):
                try:
                    os.unlink(path)
                except FileNotFoundError:
                    pass
            raise RuntimeError("The automatic rollback helper could not be started.")

        ready_deadline = time.monotonic() + 2.0
        while time.monotonic() < ready_deadline and not os.path.exists(ready_path):
            if helper.poll() is not None:
                break
            time.sleep(0.05)
        if not os.path.exists(ready_path):
            if helper.poll() is None:
                helper.terminate()
            for path in (state_path, decision_path, result_path, ready_path):
                try:
                    os.unlink(path)
                except FileNotFoundError:
                    pass
            return {"ok": False, "error": "The rollback helper did not become ready; no display change was applied."}

        apply_argv = [
            "xrandr", "--output", output_name,
            "--mode", resolution,
            "--rotate", rotation,
        ]
        if selected_rate is not None:
            apply_argv.extend(["--rate", str(selected_rate)])
        applied = subprocess.run(
            apply_argv, check=False, capture_output=True, text=True, timeout=5
        )
        if applied.returncode != 0:
            try:
                with open(decision_path, "w", encoding="ascii") as handle:
                    handle.write("revert")
            except OSError:
                pass
            return {
                "ok": False,
                "error": applied.stderr.strip() or "The display mode change failed; automatic rollback was requested.",
            }

        return {
            "ok": True,
            "token": token,
            "deadline": deadline,
            "timeout_seconds": DISPLAY_CHANGE_TIMEOUT_SECONDS,
            "helper_pid": helper.pid,
        }
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError, ValueError, RuntimeError) as error:
        return {"ok": False, "error": str(error)}


def resolve_display_change(token, keep):
    """Confirm or immediately request rollback for a pending display transaction."""
    if not isinstance(token, str) or not re.fullmatch(r"[0-9a-f]{32}", token):
        return {"ok": False, "error": "Invalid display transaction token."}
    runtime_dir = os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()
    state_path = os.path.join(runtime_dir, f"phoenix-display-{token}.json")
    decision_path = os.path.join(runtime_dir, f"phoenix-display-{token}.decision")
    result_path = os.path.join(runtime_dir, f"phoenix-display-{token}.result")
    try:
        with open(state_path, encoding="utf-8") as handle:
            state = json.load(handle)
        if os.path.exists(result_path):
            return {"ok": False, "error": "The rollback has already completed; this change can no longer be confirmed."}
        if keep and time.time() >= float(state["deadline"]):
            return {"ok": False, "error": "The confirmation period has expired; the previous display settings are being restored."}
        with open(decision_path, "w", encoding="ascii") as handle:
            handle.write("keep" if keep else "revert")
        return {"ok": True, "decision": "keep" if keep else "revert"}
    except (FileNotFoundError, OSError, ValueError, KeyError, TypeError) as error:
        return {"ok": False, "error": str(error)}
