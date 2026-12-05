# Phoenix Gaming Mode

GTK4 application prototype for managing game launcher profiles on Phoenix OS.

## First prototype

- Built-in profiles: Steam, Roblox, Roblox Studio and Custom.
- Per-profile launch command, stored at `$XDG_CONFIG_HOME/phoenix-os/gaming-mode.json` (or `~/.config/phoenix-os/gaming-mode.json`).
- Launch uses a parsed argument vector and never invokes a shell.
- Optional `gamemoderun` and `mangohud` wrappers are detected at launch; neither is required.
- The application tracks the launcher process it started and reports when that process exits.

## Compatibility notes

- Steam can be launched with the `steam` command when installed.
- Roblox and Roblox Studio profiles are placeholders for a user-configured launcher. This project does not claim native Linux compatibility or bypass anti-cheat restrictions.
- MangoHud metrics depend on graphics API, driver and game. Not every title exposes every metric.
- Feral GameMode is optional. If requested but not installed, launch is refused with an explanatory message.

## Safety and scope

- No root access, shell, CPU governor changes, process-priority changes or system-service changes.
- No background processes are killed.
- No notification policy is changed in this first iteration.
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
python3 -m unittest discover -s tests -p "test_game_mode_core.py" -v
```

GTK runtime and actual game launch behavior must still be validated in the Debian Live VM.
