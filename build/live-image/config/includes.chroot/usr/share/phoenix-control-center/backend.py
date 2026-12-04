"""Read-only adapters for NetworkManager, BlueZ and PipeWire PulseAudio.

No adapter performs a state-changing operation. All D-Bus calls are made as
the logged-in user and are bounded by a short timeout.
"""
import subprocess

from gi.repository import Gio, GLib


DBUS_TIMEOUT_MS = 2000


def _variant_value(value):
    """Unwrap nested GLib.Variant values into ordinary Python values."""
    while isinstance(value, GLib.Variant):
        value = value.unpack()
    if isinstance(value, dict):
        return {key: _variant_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(_variant_value(item) for item in value)
    return value


def _get_dbus_property(bus, service, path, interface, name):
    reply = bus.call_sync(
        service,
        path,
        "org.freedesktop.DBus.Properties",
        "Get",
        GLib.Variant("(ss)", (interface, name)),
        GLib.VariantType.new("(v)"),
        Gio.DBusCallFlags.NONE,
        DBUS_TIMEOUT_MS,
        None,
    )
    return _variant_value(reply.get_child_value(0))


def read_network_status():
    """Return NetworkManager's global state and Wi-Fi radio state."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        state = _get_dbus_property(
            bus, "org.freedesktop.NetworkManager",
            "/org/freedesktop/NetworkManager",
            "org.freedesktop.NetworkManager", "State",
        )
        wifi = _get_dbus_property(
            bus, "org.freedesktop.NetworkManager",
            "/org/freedesktop/NetworkManager",
            "org.freedesktop.NetworkManager", "WirelessEnabled",
        )
        hardware_wifi = _get_dbus_property(
            bus, "org.freedesktop.NetworkManager",
            "/org/freedesktop/NetworkManager",
            "org.freedesktop.NetworkManager", "WirelessHardwareEnabled",
        )
        labels = {
            0: "Unknown",
            10: "Sleeping",
            20: "Disconnected",
            30: "Disconnecting",
            40: "Connecting",
            50: "Connected locally",
            60: "Connected to site",
            70: "Connected globally",
        }
        return {
            "ok": True,
            "state": labels.get(int(state), f"State {state}"),
            "wifi": "On" if wifi else "Off",
            "wifi_hardware": "available" if hardware_wifi else "blocked by hardware",
        }
    except (GLib.Error, OSError, TypeError, ValueError) as error:
        return {"ok": False, "error": str(error)}


def read_bluetooth_status():
    """Inspect BlueZ adapters without changing their power state."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        reply = bus.call_sync(
            "org.bluez",
            "/",
            "org.freedesktop.DBus.ObjectManager",
            "GetManagedObjects",
            None,
            GLib.VariantType.new("(a{oa{sa{sv}}})"),
            Gio.DBusCallFlags.NONE,
            DBUS_TIMEOUT_MS,
            None,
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
                })
        if not adapters:
            return {"ok": True, "summary": "No Bluetooth adapter detected"}
        powered = sum(1 for adapter in adapters if adapter["powered"])
        return {
            "ok": True,
            "summary": f"{powered}/{len(adapters)} adapter(s) powered on",
        }
    except (GLib.Error, OSError, TypeError, ValueError, AttributeError) as error:
        return {"ok": False, "error": str(error)}


def _run_pactl(*arguments):
    result = subprocess.run(
        ["pactl", *arguments],
        check=False,
        capture_output=True,
        text=True,
        timeout=2,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or "pactl returned an error"
        raise RuntimeError(message)
    return result.stdout.strip()


def read_audio_status():
    """Read the PulseAudio-compatible PipeWire server and default sink."""
    try:
        info = _run_pactl("info")
        server_name = "Audio server detected"
        for line in info.splitlines():
            if line.lower().startswith("server name:"):
                server_name = line.split(":", 1)[1].strip()
                break
        try:
            sink = _run_pactl("get-default-sink")
        except RuntimeError:
            sink = "No default output"
        return {"ok": True, "server": server_name, "sink": sink}
    except (FileNotFoundError, subprocess.TimeoutExpired, RuntimeError, OSError) as error:
        return {"ok": False, "error": str(error)}
