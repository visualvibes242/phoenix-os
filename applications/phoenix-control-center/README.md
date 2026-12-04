# Phoenix Control Center

GTK4 application prototype for Phoenix OS.

## Current scope

- Two distinct views: **Notifications** and **Quick Controls**.
- Phoenix dark palette and a scrollable application-window layout.
- Notification settings button opens the existing XFCE notification settings tool.
- **NetworkManager:** reads global connection state and Wi-Fi radio/hardware state over the system D-Bus.
- **Wi-Fi:** an explicit confirmation precedes a request to toggle NetworkManager's Wi-Fi radio.
- **BlueZ:** enumerates Bluetooth adapters and reads their power state over the system D-Bus.
- **Bluetooth:** an explicit confirmation precedes a request to toggle the first detected adapter.
- **PipeWire:** reads the PulseAudio-compatible server name and default output through `pactl`.

## Safety boundaries

- Read operations are unprivileged and bounded by a short timeout.
- Radio changes use the native NetworkManager and BlueZ D-Bus APIs as the logged-in user.
- The application never invokes `sudo`, a shell, or a custom privileged helper.
- System PolicyKit rules and service policy decide whether a change is authorized. Authorization failures are displayed to the user; Phoenix does not attempt to bypass them.
- Wi-Fi hardware blocks are checked before requesting Wi-Fi activation.
- Bluetooth changes target one explicitly identified adapter (currently the first detected adapter).
- Each state-changing action requires a confirmation dialog.
- Audio, brightness and power controls remain read-only or unimplemented.

## Not implemented yet

- Notification history retrieval, grouping, clearing and Do Not Disturb policy.
- Wi-Fi network scanning, connection selection and saved-network management.
- Choosing among multiple Bluetooth adapters or managing pairings/devices.
- Volume changes, output switching and microphone controls.
- Brightness, Game Mode and power-profile integration.
- Side-panel behavior, global shortcut and XFCE panel integration.
- A Phoenix privileged D-Bus service; no such service should be added until a concrete privileged use case and threat model are reviewed.

## Runtime dependencies

The Live image includes `python3-gi`, `gir1.2-gtk-4.0`, `bluez`, `pulseaudio-utils`, NetworkManager and PipeWire with its PulseAudio compatibility service.

## Run in a GTK4-capable Debian environment

From the repository root:

```bash
python3 applications/phoenix-control-center/main.py
```

The code and D-Bus integrations have not yet been exercised in a built ISO. Runtime behavior, GTK dialog compatibility, authorization behavior and adapter selection must be verified in the VM before relying on these controls.
