# Phoenix Control Center

GTK4 application prototype for Phoenix OS.

## Current scope

The display subsystem's staged design and safety boundaries are documented in [Phoenix Display Manager](../../docs/display-manager.md).

- Two distinct views: **Notifications** and **Quick Controls**.
- Phoenix dark palette and a scrollable application-window layout.
- **Quick Controls layout:** Wi-Fi and Bluetooth are presented as two equal-width, compact tiles; audio and display remain full-width sections because they contain device selectors, sliders and safety explanations. No decorative dashboard cards or fake state toggles.
- Notification settings button opens the existing XFCE notification settings tool.
- **Do Not Disturb:** reads and changes XFCE Notify Daemon's `/do-not-disturb` Xfconf property as the logged-in user; the UI reflects the actual stored state and reports missing services or authorization errors.
- Notification history remains owned by the XFCE notification panel plugin; the Control Center explains where to review it rather than displaying fabricated or duplicated history.
- **NetworkManager:** reads global connection state and Wi-Fi radio/hardware state over the system D-Bus.
- **Wi-Fi:** an explicit confirmation precedes a request to toggle NetworkManager's Wi-Fi radio.
- **BlueZ:** enumerates Bluetooth adapters and reads their power state over the system D-Bus.
- **Bluetooth:** an explicit confirmation precedes a request to toggle the first detected adapter.
- **Audio output:** reads available sinks, default output, volume and mute state; supports output selection, volume and mute.
- **Microphone:** reads physical input sources and default input; supports input selection, input gain and mute.
- **Per-application audio:** reads active playback streams and supports individual stream volume and mute.
- Audio state and commands use the current user's PulseAudio-compatible `pactl` interface, normally provided by PipeWire's PulseAudio compatibility service.
- **Display:** reads X11/RandR output and backlight inventory; offers early resolution, refresh-rate and orientation changes with a 15-second confirmation and independent rollback helper.
- **Brightness:** lists detected backlight devices and offers an explicit Apply action from 5–100% only when the current session has write access and brightnessctl is available.
- **Screen Cropper:** validates a proposed rectangle and renders a proportional schematic preview. Physical cropping is not integrated. A standalone experimental script (`screen-mask.py`) tests an unprivileged X11 dock/mask with an EWMH work-area reservation; see [the prototype notes](screen-mask-prototype.md).

## Safety boundaries

- Read operations are unprivileged and bounded by a short timeout.
- Radio changes use the native NetworkManager and BlueZ D-Bus APIs as the logged-in user.
- Audio changes use `pactl` as the logged-in user; no root access or shell is used.
- All subprocess calls use argument arrays, never shell command strings.
- Volume values are clamped to 0–100%.
- Before changing a device default or application stream, the backend checks that the selected name or stream ID still exists.
- Audio controls affect only the current user session. They do not change system-wide permissions or install services.
- System PolicyKit rules and service policy decide whether radio changes are authorized. Authorization failures are displayed; Phoenix does not attempt to bypass them.
- Wi-Fi hardware blocks are checked before requesting Wi-Fi activation.
- Bluetooth changes target one explicitly identified adapter (currently the first detected adapter).
- Wi-Fi and Bluetooth state changes require a confirmation dialog.
- Display changes require a 15-second confirmation; a separate unprivileged helper must signal readiness before the change and restores the prior mode/refresh rate/position/orientation if the user does not confirm.

## Not implemented yet

- Notification history retrieval, grouping, clearing and Do Not Disturb policy.
- Wi-Fi network scanning, connection selection and saved-network management.
- Choosing among multiple Bluetooth adapters or managing pairings/devices.
- Audio profiles, per-channel balance, equalizer, effects, audio routing and advanced PipeWire graph editing.
- Brightness support is conditional: it requires a detected sysfs backlight, brightnessctl, and write permission for the logged-in user. Unsupported or read-only devices remain read-only; Phoenix does not use sudo or a privileged helper. Hardware behavior still needs runtime validation.
- Screen Cropper remains preview-only in the Control Center. The separate Screen Mask script is experimental, is not exposed in the UI, and must pass Xfwm4/X11 compatibility, restoration, fullscreen and session-failure tests before any integration.
- A Phoenix-owned notification timeline, grouping, clear actions, per-app policies and quiet hours; current history remains in XFCE's panel plugin.
- Game Mode launch integration and power-profile integration.
- Side-panel behavior, global shortcut and XFCE panel integration.
- A Phoenix privileged D-Bus service; no such service should be added until a concrete privileged use case and threat model are reviewed.

## Runtime dependencies

The Live image includes `python3-gi`, `gir1.2-gtk-4.0`, `python3-xlib`, `bluez`, `pulseaudio-utils`, `xfconf` (including `xfconf-query`), NetworkManager and PipeWire with its PulseAudio compatibility service.

## Run in a GTK4-capable Debian environment

From the repository root:

```bash
python3 applications/phoenix-control-center/main.py
```

The code and D-Bus/audio integrations have not yet been exercised in a built ISO. Runtime behavior, pactl JSON support, GTK widget compatibility, device switching, audio stream behavior, xrandr parsing, timed display rollback and sysfs backlight detection must be verified in the VM before relying on these controls.


## Gaming Mode in Quick Controls and taskbar

- The Phoenix taskbar includes a launcher for the installed Gaming Mode desktop entry.
- Quick Controls provides a direct **Open Gaming Mode** action and reads the local CPU-governor transaction file without changing it.
- The displayed state distinguishes active temporary tuning, pending review and unreadable recovery data. It explicitly does not claim that a game is running.
- Starting a game, applying a performance profile and restoring CPU settings remain in the Gaming Mode application, where the existing confirmation and conflict-safe rollback flow is enforced.
