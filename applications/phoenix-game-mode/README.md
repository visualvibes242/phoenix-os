# Phoenix Gaming Mode

GTK4 application prototype for managing game launcher profiles on Phoenix OS.

## First prototype

- Built-in profiles: Steam, Roblox, Roblox Studio and Custom.
- Per-profile launch command, stored at `$XDG_CONFIG_HOME/phoenix-os/gaming-mode.json` (or `~/.config/phoenix-os/gaming-mode.json`).
- Launch uses a parsed argument vector and never invokes a shell.
- Optional `gamemoderun` and `mangohud` wrappers are detected at launch; neither is required.
- The application tracks the launcher process and its descendants through `/proc`, retaining already-seen child PIDs (with start-time checks to avoid PID-reuse mistakes) if they are reparented after the launcher exits.
- Each profile can optionally define exact executable basenames to recognize (comma-separated in the UI). Phoenix compares these names against the process comm name, executable symlink basename and first command-line argument basename. This is a user-configured match, not automatic game discovery. For Steam only, Phoenix also compares the live process table with a pre-launch baseline and considers exact-name processes that appeared afterwards under the current UID. This can detect games delegated to an already-running Steam daemon. After the Steam launcher exits, Phoenix waits up to 90 seconds for a matching process. The match is a temporal association, not proof that Steam launched the process; another same-user program started during that window could match. Processes already present before launch and processes owned by other users are excluded. A detected delegated process keeps the Gaming Mode session active until it exits.
- A lightweight local monitor displays CPU utilization, RAM use and the highest available thermal-zone/hwmon reading, refreshed every two seconds. Missing temperature sensors are shown as unavailable rather than guessed.

## Keyboard shortcut

The Live image configures `Super+G` (Windows key + G) in the XFCE keyboard-shortcuts channel to launch `/usr/share/phoenix-game-mode/main.py`. The binding is installed through `/etc/skel` for the Live user profile. It is covered by a configuration test; the actual key event still requires validation in an XFCE session.

## Compatibility notes

- Steam can be launched with the `steam` command when installed.
- Roblox and Roblox Studio profiles are placeholders for a user-configured launcher. This project does not claim native Linux compatibility or bypass anti-cheat restrictions.
- MangoHud metrics depend on graphics API, driver and game. Not every title exposes every metric.
- Feral GameMode is optional. If requested but not installed, launch is refused with an explanatory message.

## Performance profiles (advisory prototype)

- The UI exposes three user-selected intentions: Balanced, Performance and Economy. Selecting a profile alone changes nothing. A separate, explicit confirmation is required before the supported temporary CPU governor adjustment is applied.
- The policy engine evaluates the available system temperature reading and RAM pressure. At 85 °C it recommends Economy; at 95 °C it marks the thermal state critical and recommends Economy. At 85% RAM use it warns about memory pressure; at 95% it warns that memory is nearly saturated.
- The temperature reader reports the highest available thermal-zone/hwmon sensor, which is not guaranteed to be the CPU or GPU sensor. Missing or invalid sensor readings remain unknown; Phoenix does not invent values.
- These are conservative advisory thresholds, not hardware-enforced thermal limits. The prototype does not automatically switch profiles, throttle hardware, close applications or promise higher FPS. Real thresholds and any future reversible actions require testing on supported hardware first.

## Performance capability discovery (read-only prototype)

- Phoenix inspects available CPU `cpufreq` governor files and read/write permissions, detects `powerprofilesctl` and reads its current profile when possible, and checks whether the optional `gamemoderun`/`gamemoded` binaries exist.
- If both Power Profiles Daemon and `cpufreq` are present, the planning layer selects Power Profiles Daemon as the single management backend; it does not propose simultaneous control paths.
- A declarative plan identifies a possible target (`balanced`/`performance`/`power-saver`, or a supported CPU governor) and the CPU interfaces where it is exposed. The current UI can apply only the cpufreq plan after explicit confirmation; Power Profiles Daemon remains proposal-only.
- The first apply/restore prototype supports only CPU `cpufreq` governors, and only when every detected CPU interface is writable and supports the same target. Power Profiles Daemon is detection-only in this iteration to prevent competing control paths.
- Applying requires an explicit confirmation in the UI. Phoenix writes a private session snapshot before changing anything, verifies each write, restores the original governor when the game session ends or Gaming Mode closes, and offers manual recovery after an interrupted run.
- At graphical user login, a separate lightweight GTK recovery helper (`performance-recovery.py`) checks for a pending snapshot without launching the Gaming Mode dashboard. It is registered through `/etc/xdg/autostart/phoenix-performance-recovery.desktop` in the Live image. The helper inspects state read-only and asks for confirmation before restoring. It restores only values still equal to Phoenix's target; external changes remain untouched. If no safe value can be restored or the snapshot is malformed, it reports the situation and retains the file. The Gaming Mode dashboard also keeps its manual **Restore settings** action as a fallback.
- Restoration is conditional: Phoenix restores a value only if it still equals the value Phoenix applied. If the user or another service changed it to a different value, Phoenix preserves that external change and keeps a recovery record for review. A separate actor setting the exact same target value is indistinguishable from Phoenix's own value at the sysfs interface; in that edge case restoration cannot identify the external intent. The snapshot is stored under `$XDG_STATE_HOME/phoenix-os/` (or `~/.local/state/phoenix-os/`) with restrictive file permissions.
- No `sudo`, privileged helper, service changes, process-priority changes or GPU frequency writes are implemented. If write permission is absent, CPU coverage is incomplete, a governor is unsupported, or the backend is Power Profiles Daemon, application is refused.

## Fullscreen-aware focus

- An optional second notification mode activates XFCE Do Not Disturb only while the active X11 window is marked fullscreen and its `_NET_WM_PID` belongs to a verified game process. Phoenix requires an exact user-configured executable-name match for a tracked process, then also trusts that process's tracked descendants (for games that delegate rendering to helpers). Explicitly matched Steam-delegated processes are accepted after PID/start-time validation. The launcher alone is not enough; if no executable names are configured or no game process is recognized, fullscreen focus remains inactive. The session-wide and fullscreen-only modes are mutually exclusive.
- On leaving that fullscreen state, Phoenix attempts to restore the previous notification preference. If the user turns Do Not Disturb off manually during the fullscreen period, the existing controller preserves that choice.
- Detection depends on X11/EWMH support and the window manager publishing a usable PID. Missing metadata, stale/reused PIDs, unrecognized launchers or Wayland sessions fail closed: Phoenix does not infer fullscreen from window size and does not enable focus. The process snapshot already collected by the activity monitor is reused, avoiding an extra `/proc` scan.
- This iteration does not alter XFCE compositing, animation, resolution, or graphics settings. Those changes need separate hardware/session testing before automation.

## Safety and scope

- No root access, shell, process-priority changes or system-service changes. The only system tuning write in this prototype is the explicitly confirmed, reversible `cpufreq` governor session described above. The optional notification focus changes only the current user's XFCE notification preference and attempts to restore it safely.
- No background processes are killed.
- Notification focus is optional and unchecked by default. The session-wide mode uses XFCE Notifyd's `/do-not-disturb` setting for the game session; the fullscreen-only mode toggles it only on game fullscreen transitions. Both attempt to restore the previous value when appropriate or when Gaming Mode closes. If DND was already enabled, Phoenix leaves it enabled. If the user turns DND off during the session, Phoenix does not turn it back on. DND can hide notification banners broadly; Phoenix does not filter individual apps or guarantee that urgent alerts bypass DND. Notification history remains the place to review suppressed banners. If immediate banners from important apps are essential, leave this option disabled.
- The launcher process may exit while a child game remains open; the UI explicitly reports this limitation.
- No FPS or performance improvement is promised.

## Dependencies

The Live image already includes Python GTK4 bindings. Optional wrappers can be installed separately: `gamemode` and `mangohud`.

Run from the repository root:

```bash
python3 applications/phoenix-game-mode/main.py
```

Run core tests:

```bash
python3 -m unittest discover -s tests -p "test_game_mode_*.py" -v
```

CPU/RAM parsing, temperature-sensor handling, process-tree tracking, exact configured executable matching, verified game-window PID selection, helper descendants and PID-reuse rejection are covered by unit tests. GTK runtime, real sensor availability and actual game launch behavior must still be validated in the Debian Live VM.
