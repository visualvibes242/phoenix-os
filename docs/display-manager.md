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
- The first prototype reads backlight state only; it does not write brightness.
- Virtual machines can validate parsing and UI flow but cannot validate the physical panel, Intel driver, firmware, backlight or damaged screen.

## Planned phases

1. **Harden display transactions:** validate timeout, explicit revert, keep confirmation, app termination, helper startup failure, helper crash, rejected modes, disconnected outputs and multi-monitor layouts.
2. **Brightness:** evaluate brightnessctl and desktop-session authorization. Never add an unrestricted root helper.
3. **Screen Cropper:** investigate a reversible cropped workspace using the selected X11 stack. RandR framebuffer, transform and panning behavior varies by driver. Cropping the desktop does not repair a physically damaged panel and is not guaranteed to solve a damaged-screen problem.
4. **Profiles:** save and restore named layouts only after transaction handling is stable, with validation against currently connected hardware.

## Validation

Use the Phoenix Display Manager cases in docs/prototype-test-plan.md. A VM is the first test environment, followed by the physical target only after the VM rollback tests pass. No ISO build, GTK runtime test or physical display test has yet been completed for this feature.
