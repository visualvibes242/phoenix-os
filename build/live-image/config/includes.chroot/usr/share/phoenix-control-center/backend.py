"""Network, Bluetooth and audio adapters for Phoenix Control Center.

Read operations are unprivileged. Radio toggles use the native system D-Bus
APIs as the logged-in user; PolicyKit/system policy decides authorization.
No shell or root helper is used.
"""
import subprocess

from gi.repository import Gio, GLib


DBUS_TIMEOUT_MS = 3000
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
        text=True, timeout=2,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "pactl returned an error")
    return result.stdout.strip()


def read_audio_status():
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
