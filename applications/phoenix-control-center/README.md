# Phoenix Control Center

GTK4 application prototype for Phoenix OS.

## Current scope

- Two distinct views: **Notifications** and **Quick Controls**.
- Phoenix dark palette and a simple application-window layout.
- Notification settings button opens the existing XFCE notification settings tool.
- **NetworkManager:** reads global connection state and Wi-Fi radio/hardware state over the system D-Bus.
- **BlueZ:** enumerates Bluetooth adapters and reads their power state over the system D-Bus.
- **PipeWire:** reads the PulseAudio-compatible server name and default output through `pactl`.
- A manual refresh button updates the read-only status cards.

## Safety boundaries

- The current adapters are read-only.
- No radio, audio, brightness or power setting is changed.
- No root process, privileged helper or Polkit action is invoked.
- D-Bus calls have a short timeout; `pactl` is launched with an argument array, never through a shell, and has a two-second timeout.
- Missing services or devices are shown as unavailable rather than treated as fatal errors.

## Not implemented yet

- Notification history retrieval, grouping, clearing and Do Not Disturb policy.
- Wi-Fi and Bluetooth toggles or connection management.
- Volume changes, output switching and microphone controls.
- Brightness, Game Mode and power-profile integration.
- Side-panel behavior, global shortcut and XFCE panel integration.
- A privileged D-Bus service and Polkit authorization for future privileged actions.

## Runtime dependencies

The Live image includes `python3-gi`, `gir1.2-gtk-4.0`, `bluez`, `pulseaudio-utils`, NetworkManager and PipeWire with its PulseAudio compatibility service.

## Run in a GTK4-capable Debian environment

From the repository root:

```bash
python3 applications/phoenix-control-center/main.py
```

The application and D-Bus integrations have not yet been exercised in a built ISO. Runtime behavior must be verified in the VM before enabling any state-changing controls.
