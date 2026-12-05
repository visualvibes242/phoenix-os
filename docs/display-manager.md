# Phoenix Display Manager

## Current prototype

The first implementation targets the selected X11 session. It inventories connected RandR outputs, current resolution/position/orientation, available modes and refresh rates, and readable backlight values from sysfs.

The Control Center now exposes a cautious early control for one output at a time: resolution, refresh rate and orientation. Before applying a change, the backend validates the requested output and mode against a fresh RandR inventory, records the previous mode/rate/position/orientation, writes a private transaction state file, starts an independent rollback helper, and waits for the helper's ready signal. Only then does it ask XRandR to apply the new settings.

The user has 15 seconds to choose **Keep this display** or **Revert now**. If the window closes or no decision arrives, the helper restores the previous output configuration. The helper runs unprivileged in the same desktop session and does not use sudo or a shell. A helper that cannot start or signal readiness prevents the display change from being attempted.

## Safety and limitations

- This is an early prototype, not yet validated on an ISO or physical hardware. Do not rely on it until the complete rollback test matrix passes.
- Only a single selected output is modified. Other outputs are not intentionally reconfigured; multi-monitor behavior still requires testing.
- The rollback helper is a separate process, but it is not a system service. A crash, forced termination, session teardown, X server failure or system power loss may still prevent rollback. The test plan must exercise failure cases before normal use.
- No privileged service, sudo rule, shell command string or direct sysfs write is introduced.
- Only outputs, resolutions, refresh rates and orientations found in a fresh RandR inventory are accepted.
- Brightness can be changed only when a detected sysfs backlight is writable by the logged-in user and `brightnessctl` is installed. The UI requires an explicit Apply action and restricts the range to 5–100% to reduce the risk of accidentally making the panel unusably dark.
- The backend rechecks the device path and write permission immediately before every change, invokes `brightnessctl` with an argument array (no shell), and never requests sudo or uses a custom privileged helper.
- A failed permission check leaves the device read-only. The presence of a backlight device alone does not imply that brightness control is available.
- Screen Cropper validates geometry and renders a schematic preview only; no crop is applied. A VM can test input validation and preview layout but cannot prove that a physical panel can hide a damaged region.

## Planned phases

1. **Harden display transactions:** validate timeout, explicit revert, keep confirmation, app termination, helper startup failure, helper crash, rejected modes, disconnected outputs and multi-monitor layouts.
2. **Brightness:** the initial user-session implementation is in place; validate udev permissions, slider behavior, command errors and real panel response before relying on it.
3. **Screen Cropper:** geometry validation feeds a proportional 2D schematic preview. The current actuation proposal is an unprivileged X11 dock/mask window using EWMH _NET_WM_STRUT_PARTIAL to reserve one screen edge, without changing RandR modes or transforms. This is an experimental design only; see [Decision 0005](decisions/0005-screen-cropper-actuation-strategy.md). It must pass the XFCE/Xfwm4, multi-monitor, fullscreen, crash and session tests before any Apply control is exposed. The preview itself is not a live screenshot. A desktop mask does not repair a physically damaged panel or electrically disable its pixels.
4. **Profiles:** save and restore named layouts only after transaction handling is stable, with validation against currently connected hardware.

## Validation

Use the Phoenix Display Manager cases in docs/prototype-test-plan.md. A VM is the first test environment, followed by the physical target only after the VM rollback tests pass. No ISO build, GTK runtime test or physical display test has yet been completed for this feature.
