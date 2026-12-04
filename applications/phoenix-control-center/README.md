# Phoenix Control Center

First GTK4 interface prototype for Phoenix OS.

## Current scope

- Two distinct views: **Notifications** and **Quick Controls**.
- Phoenix dark palette and a simple responsive layout.
- Notification settings button opens the existing XFCE notification settings tool.
- Network, Bluetooth, audio, display and performance areas are currently informational placeholders.

## Not implemented yet

- Notification history retrieval, grouping, clearing and Do Not Disturb policy.
- Wi-Fi, Bluetooth, PipeWire, brightness or power-profile controls.
- Game Mode integration.
- Side-panel behavior, global shortcut and XFCE panel integration.
- Privileged D-Bus service and Polkit authorization.

System-changing controls are deliberately not active until their adapters and permission flows exist. This is an application-window prototype, not yet the finished slide-out notification panel.

## Run in a GTK4-capable Debian environment

Install the runtime dependencies listed in the Phoenix Live image package list, then run:

```bash
python3 applications/phoenix-control-center/main.py
```

The prototype has not yet been built or tested on the target machine or in a Live ISO.
