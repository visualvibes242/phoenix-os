# Phoenix Display Manager

## Prototype scope

The first implementation is deliberately read-only and targets the selected X11 session.

It reports:
- connected RandR outputs;
- primary output, current mode and desktop geometry/position;
- modes and refresh rates reported by xrandr --query (* current, + preferred);
- readable backlight devices exposed under /sys/class/backlight, including current and maximum raw values.

The GTK4 Control Center refreshes this inventory on demand. The Live image includes x11-xserver-utils for the xrandr command.

## Safety rules

- Inventory commands must never change a display mode, orientation, output position or brightness.
- No sudo, shell command string, privileged helper or direct sysfs write is permitted.
- A missing X server, missing xrandr, inaccessible backlight device or unsupported hardware must produce a clear unavailable state rather than a crash.
- The first prototype does not write brightness values.
- A mode/layout change must not be implemented until a timed confirmation and automatic rollback have been designed, tested, and proven to restore the previous layout after timeout, application exit and failed confirmation.
- Do not apply a mode that is not present in the fresh RandR inventory.
- Do not assume that a virtual machine validates physical panel, GPU, backlight, hot-plug or firmware behavior.

## Planned phases

1. **Inventory (current):** read connected outputs, modes, refresh rates and backlight values.
2. **Safe controls:** add mode, orientation and primary-output changes only behind a tested transaction with automatic rollback.
3. **Brightness:** evaluate brightnessctl and desktop-session authorization; never add an unrestricted root helper.
4. **Screen Cropper:** investigate whether a useful, reversible cropped workspace can be provided on the selected X11 stack. RandR framebuffer/transform/panning behavior varies by driver and must be validated on real hardware. Cropping the desktop does not repair a physically damaged panel and must not be presented as a guaranteed fix.
5. **Profiles:** only after the previous phases are stable, save and restore named display layouts with validation against currently connected hardware.

## Validation

Use the checklist in prototype-test-plan.md, sections D and G. The VM can validate parsing and UI behavior with virtual displays, but the target laptop must later be tested for its actual internal panel, Intel graphics driver, backlight interface and external display behavior.

No ISO build or hardware test has yet been completed for this feature.
