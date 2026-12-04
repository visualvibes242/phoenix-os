# Decision 0003: User-session audio controls

- **Status:** Accepted for prototype; runtime validation pending.
- **Date:** 2026-12-05

## Context

Phoenix Control Center needs accessible controls for audio output, microphone input and per-application playback without creating a privileged system service.

## Decision

1. Use the PulseAudio-compatible `pactl` interface exposed by PipeWire/WirePlumber in the logged-in desktop session.
2. Enumerate output sinks, physical input sources and active playback streams using pactl's JSON output.
3. Exclude monitor sources from the microphone input list.
4. Provide default output/input selection, output volume/mute, microphone gain/mute, and per-application playback volume/mute.
5. Clamp volume requests to the 0–100% UI range.
6. Validate output/input names and application stream IDs against fresh enumeration before applying changes.
7. Invoke pactl with argument arrays, never through a shell, with bounded execution time.
8. Do not use root, sudo, a custom privileged helper, or a system-wide audio configuration path.

## Consequences and limitations

- Controls apply to the current user's audio session and depend on the PipeWire PulseAudio compatibility service.
- JSON output support and the exact fields returned by the installed pactl version must be validated on Debian 13.
- Application controls are available only while the application's playback stream exists.
- Advanced routing, per-channel balance, equalizer, effects and graph editing remain out of scope.
- These controls are provisional until tested in a Debian 13 Live session in VirtualBox and then on supported hardware.
