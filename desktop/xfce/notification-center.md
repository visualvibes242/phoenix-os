# Phoenix Notification Center & Quick Controls

## Product goal

Provide a compact, keyboard-accessible side panel with two distinct tabs, as already chosen for Phoenix OS:

1. **Notifications** — review and manage alerts.
2. **Quick Controls** — change common device and session settings.

The first prototype must stay lightweight and use XFCE/D-Bus services already present. Do not replace the notification protocol or write hardware controls that bypass system services.

## Tab 1 — Notifications

### First prototype

- Use `xfce4-notifyd` as the Freedesktop notification server.
- Keep notification popups unobtrusive, readable and short-lived.
- Provide access to the notification history through the XFCE notification panel plugin.
- Test application icons, long text, urgency and dismissal.
- Do Not Disturb must be available in the final Phoenix interface; do not claim it is implemented by the current panel configuration until wired and tested.

### Target behavior

- Group notifications by application.
- Separate urgent alerts from ordinary notifications.
- Clear one notification or clear all, with confirmation only where loss of information could be surprising.
- Per-application notification permissions and quiet hours.
- DND toggle with a visible active state.
- Retain a bounded history and provide a clear-history action.
- Do not expose notification contents on the lock screen by default; make previews configurable.
- Do not store sensitive notification content in telemetry.

## Tab 2 — Quick Controls

### First planned controls

| Control | Expected behavior | Backend / safety |
|---|---|---|
| Wi-Fi | Open networks, connect/disconnect, saved networks | NetworkManager; authentication for protected changes |
| Bluetooth | Toggle adapter, open device list | BlueZ; only if adapter exists |
| Audio | Output/input selection and volume | PipeWire + WirePlumber |
| Brightness | Adjust display brightness | Backlight interface when supported; otherwise unavailable |
| Game Mode | Activate/deactivate selected profile | Phoenix Game Mode service; show current profile |
| Power profile | Balanced / Economy / Performance | Only expose profiles supported by hardware and policy |
| Settings | Open Phoenix Settings | Launch the relevant settings page |

### Interaction principles

- A toggle must reflect actual system state, not just a UI preference.
- Disable controls when hardware or a backend is unavailable, with a short explanation.
- Do not silently disconnect an active network or audio device.
- Never expose raw privileged shell commands to the UI.
- Sensitive operations go through a small privileged service using D-Bus and Polkit.
- Keep the panel responsive; backend errors must not freeze the desktop.
- Keyboard navigation and clear focus states are required.

## Architecture direction

- Notification delivery: `org.freedesktop.Notifications` via XFCE Notify Daemon.
- Notification history: initially use the XFCE notification plugin/log functionality; evaluate a Phoenix-owned store only if the native capabilities are insufficient.
- Network state/actions: NetworkManager D-Bus API.
- Bluetooth: BlueZ D-Bus API.
- Audio: PipeWire/WirePlumber interfaces.
- Brightness and power profiles: use supported system interfaces; never write arbitrary hardware values.
- UI: GTK4 for the future Phoenix panel, with a small adapter layer for service state and actions.
- Privileged changes: Polkit-authorized D-Bus service; no blanket root UI.

## Current implementation status

- [x] XFCE Notify Daemon is included in the desktop package list.
- [x] Initial notification preferences file added to the Live skeleton.
- [x] XFCE notification-history panel plugin added to the taskbar configuration.
- [ ] Verify plugin identifier and availability in Debian 13 Trixie package build.
- [ ] Verify notification preference keys and visual behavior in the Live ISO.
- [x] Implement the two-tab GTK4 Control Center shell.
- [x] Read and toggle XFCE Notify Daemon Do Not Disturb through `xfconf-query` as the current user.
- [ ] Build a Phoenix-owned notification timeline; current history remains in the XFCE panel plugin.
- [ ] Connect and validate remaining real system state and actions for each quick control.
- [ ] Add accessibility and keyboard interaction tests.

**Important:** The GTK4 two-tab Control Center now exists, and its Do Not Disturb switch reads/writes the real XFCE Notify Daemon preference. Notification history is still provided by the XFCE panel plugin; Phoenix does not yet own a notification database, grouping, clear actions, per-app policy or quiet hours. The other controls have differing implementation states documented in the Control Center README.
