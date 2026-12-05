"""Network, Bluetooth and audio adapters for Phoenix Control Center.

System radio controls use native D-Bus APIs as the logged-in user.
Audio controls use the user's PulseAudio-compatible pactl interface.
No shell or root helper is used.
"""
import json
import re
import subprocess

from gi.repository import Gio, GLib


DBUS_TIMEOUT_MS = 3000
PACTL_TIMEOUT_SECONDS = 3
NM_SERVICE = "org.freedesktop.NetworkManager"
NM_PATH = "/org/freedesktop/NetworkManager"
NM_INTERFACE = "org.freedesktop.NetworkManager"
BLUEZ_SERVICE = "org.bluez"
PROPERTIES_INTERFACE = "org.freedesktop.DBus.Properties"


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
                r"^(\\S+)\\s+connected(?:\\s+(primary))?(?:\\s+(\\d+x\\d+\\+\\d+\\+\\d+))?",
                line,
            )
            if header:
                if current is not None:
                    outputs.append(current)
                geometry = header.group(3) or ""
                mode_match = re.match(r"(\\d+x\\d+)\\+(\\d+)\\+(\\d+)", geometry)
                current = {
                    "name": header.group(1),
                    "primary": bool(header.group(2)),
                    "geometry": geometry or "No active mode",
                    "current_mode": mode_match.group(1) if mode_match else "",
                    "position": (
                        f"{mode_match.group(2)}, {mode_match.group(3)}"
                        if mode_match else ""
                    ),
                    "modes": [],
                }
                continue

            if current is None:
                continue
            mode_line = re.match(r"^\\s+(\\d+x\\d+)\\s+(.+)$", line)
            if not mode_line:
                continue
            flags = mode_line.group(2).split()
            rates = []
            for token in flags:
                rate_match = re.fullmatch(r"(\\d+(?:\\.\\d+)?)([*+]*)", token)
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
                        backlights.append({
                            "name": entry,
                            "current": current_value,
                            "maximum": maximum,
                            "percent": round(current_value * 100 / maximum),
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
