#!/usr/bin/env python3
"""Experimental, reversible X11 edge mask for Phoenix OS.

This is a session-only prototype. It does not alter RandR modes or require root.
Run it from an X11 session and stop it with Ctrl+C to remove the mask.
"""
from __future__ import annotations

import argparse
import os
import re
import signal
import subprocess
import sys
import time

try:
    from Xlib import X, Xatom, display
except ImportError:
    print("Screen Mask: missing dependency python3-xlib.", file=sys.stderr)
    raise SystemExit(2)


MAX_EDGE_FRACTION = 0.40
WORKAREA_TIMEOUT_SECONDS = 3.0
POLL_INTERVAL_SECONDS = 0.05
ACTIVE_MODE_RE = re.compile(
    r"^\S+ connected(?: primary)?\s+(\d+)x(\d+)\+(-?\d+)\+(-?\d+)",
    re.MULTILINE,
)


def read_active_outputs() -> list[tuple[int, int, int, int]]:
    try:
        result = subprocess.run(
            ["xrandr", "--query"],
            check=True,
            capture_output=True,
            text=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"Impossible de lire les sorties RandR : {exc}") from exc
    return [tuple(map(int, match)) for match in ACTIVE_MODE_RE.findall(result.stdout)]


def get_cardinals(window, atom, description: str) -> list[int]:
    prop = window.get_full_property(atom, Xatom.CARDINAL)
    if prop is None or prop.format != 32:
        raise RuntimeError(f"Propriété EWMH absente ou invalide : {description}")
    return [int(value) for value in prop.value]


def get_atoms(window, atom, description: str) -> list[int]:
    prop = window.get_full_property(atom, Xatom.ATOM)
    if prop is None or prop.format != 32:
        raise RuntimeError(f"Propriété EWMH absente ou invalide : {description}")
    return [int(value) for value in prop.value]


def workarea_for_desktop(root, atoms, desktop: int) -> tuple[int, int, int, int]:
    values = get_cardinals(root, atoms["_NET_WORKAREA"], "_NET_WORKAREA")
    start = desktop * 4
    if len(values) < start + 4:
        raise RuntimeError("La propriété _NET_WORKAREA est incomplète.")
    return tuple(values[start : start + 4])


def expected_workarea(
    baseline: tuple[int, int, int, int], edge: str, size: int
) -> tuple[int, int, int, int]:
    x, y, width, height = baseline
    if edge == "left":
        return x + size, y, width - size, height
    if edge == "right":
        return x, y, width - size, height
    if edge == "top":
        return x, y + size, width, height - size
    return x, y, width, height - size


def build_struts(edge: str, size: int, width: int, height: int) -> list[int]:
    # EWMH order: left, right, top, bottom, then the four partial ranges.
    if edge == "left":
        return [size, 0, 0, 0, 0, height - 1, 0, 0, 0, 0, 0, 0]
    if edge == "right":
        return [0, size, 0, 0, 0, 0, 0, height - 1, 0, 0, 0, 0]
    if edge == "top":
        return [0, 0, size, 0, 0, 0, 0, 0, 0, width - 1, 0, 0]
    return [0, 0, 0, size, 0, 0, 0, 0, 0, 0, 0, width - 1]


def window_geometry(edge: str, size: int, width: int, height: int):
    if edge == "left":
        return 0, 0, size, height
    if edge == "right":
        return width - size, 0, size, height
    if edge == "top":
        return 0, 0, width, size
    return 0, height - size, width, size


def parse_args():
    parser = argparse.ArgumentParser(
        description="Masque temporairement une bande au bord du bureau X11."
    )
    parser.add_argument(
        "--edge", choices=("left", "right", "top", "bottom"), default="right"
    )
    parser.add_argument(
        "--size", type=int, default=160, help="Largeur/hauteur de la bande en pixels."
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if os.environ.get("XDG_SESSION_TYPE", "").lower() != "x11":
        print("Screen Mask refuse de démarrer : session X11 requise.", file=sys.stderr)
        return 2
    if not os.environ.get("DISPLAY"):
        print("Screen Mask refuse de démarrer : DISPLAY absent.", file=sys.stderr)
        return 2

    outputs = read_active_outputs()
    dpy = display.Display()
    window = None
    try:
        screen = dpy.screen()
        root = screen.root
        width, height = int(screen.width_in_pixels), int(screen.height_in_pixels)
        if len(outputs) != 1 or outputs[0] != (width, height, 0, 0):
            raise RuntimeError(
                "Configuration refusée : une seule sortie active doit couvrir "
                "exactement tout le bureau X11 depuis (0, 0)."
            )
        limit = int((width if args.edge in ("left", "right") else height) * MAX_EDGE_FRACTION)
        if args.size <= 0 or args.size > limit:
            raise RuntimeError(
                f"Taille refusée : choisir entre 1 et {limit} pixels "
                "(maximum 40 % du bord)."
            )

        atom_names = (
            "_NET_SUPPORTED",
            "_NET_WM_WINDOW_TYPE",
            "_NET_WM_WINDOW_TYPE_DOCK",
            "_NET_WM_STRUT_PARTIAL",
            "_NET_WM_STRUT",
            "_NET_WM_DESKTOP",
            "_NET_NUMBER_OF_DESKTOPS",
            "_NET_CURRENT_DESKTOP",
            "_NET_WORKAREA",
        )
        atoms = {name: dpy.intern_atom(name) for name in atom_names}
        supported = get_atoms(root, atoms["_NET_SUPPORTED"], "_NET_SUPPORTED")
        required = (
            "_NET_WM_WINDOW_TYPE",
            "_NET_WM_WINDOW_TYPE_DOCK",
            "_NET_WM_STRUT_PARTIAL",
            "_NET_WORKAREA",
        )
        missing = [name for name in required if atoms[name] not in supported]
        if missing:
            raise RuntimeError(
                "Gestionnaire de fenêtres EWMH incompatible ; propriétés absentes : "
                + ", ".join(missing)
            )

        desktop_values = get_cardinals(
            root, atoms["_NET_NUMBER_OF_DESKTOPS"], "_NET_NUMBER_OF_DESKTOPS"
        )
        current_values = get_cardinals(
            root, atoms["_NET_CURRENT_DESKTOP"], "_NET_CURRENT_DESKTOP"
        )
        if not desktop_values or not current_values or desktop_values[0] < 1:
            raise RuntimeError("Impossible de déterminer les bureaux virtuels.")
        desktop_count = desktop_values[0]
        current_desktop = current_values[0]
        if current_desktop >= desktop_count:
            raise RuntimeError("Le bureau virtuel courant est invalide.")
        baseline = workarea_for_desktop(root, atoms, current_desktop)
        target = expected_workarea(baseline, args.edge, args.size)
        if target[2] <= 0 or target[3] <= 0:
            raise RuntimeError("La zone de travail restante serait invalide.")

        x, y, win_width, win_height = window_geometry(
            args.edge, args.size, width, height
        )
        window = root.create_window(
            x,
            y,
            win_width,
            win_height,
            0,
            screen.root_depth,
            X.InputOutput,
            X.CopyFromParent,
            background_pixel=screen.black_pixel,
            event_mask=X.ExposureMask,
        )
        window.set_wm_name("Phoenix Screen Mask — expérimental")
        window.set_wm_class("phoenix-screen-mask", "PhoenixScreenMask")
        window.change_property(
            atoms["_NET_WM_WINDOW_TYPE"],
            Xatom.ATOM,
            32,
            [atoms["_NET_WM_WINDOW_TYPE_DOCK"]],
        )
        window.change_property(
            atoms["_NET_WM_STRUT_PARTIAL"],
            Xatom.CARDINAL,
            32,
            build_struts(args.edge, args.size, width, height),
        )
        # Legacy four-value strut for window managers that consult both forms.
        window.change_property(
            atoms["_NET_WM_STRUT"],
            Xatom.CARDINAL,
            32,
            build_struts(args.edge, args.size, width, height)[:4],
        )
        window.change_property(
            atoms["_NET_WM_DESKTOP"],
            Xatom.CARDINAL,
            32,
            [0xFFFFFFFF],
        )
        window.map()
        dpy.sync()

        deadline = time.monotonic() + WORKAREA_TIMEOUT_SECONDS
        verified = False
        while time.monotonic() < deadline:
            dpy.sync()
            try:
                actual = workarea_for_desktop(root, atoms, current_desktop)
            except RuntimeError:
                actual = ()
            if actual == target:
                verified = True
                break
            time.sleep(POLL_INTERVAL_SECONDS)
        if not verified:
            raise RuntimeError(
                "Le gestionnaire de fenêtres n'a pas réservé la zone attendue. "
                "Le masque est retiré ; aucune modification n'est conservée."
            )

        # A correct work area is not enough if the WM moved or resized the mask.
        geometry = window.get_geometry()
        translated = window.translate_coords(root, 0, 0)
        actual_geometry = (
            int(translated.dst_x),
            int(translated.dst_y),
            int(geometry.width),
            int(geometry.height),
        )
        expected_geometry = (x, y, win_width, win_height)
        if actual_geometry != expected_geometry:
            raise RuntimeError(
                "Le gestionnaire de fenêtres a déplacé ou redimensionné le masque "
                f"(attendu {expected_geometry}, obtenu {actual_geometry}). "
                "Le masque est retiré."
            )

        print(
            f"Screen Mask actif : bord {args.edge}, {args.size}px. "
            "Arrêter avec Ctrl+C pour restaurer la zone de travail."
        )
        running = True

        def request_stop(_signum, _frame):
            nonlocal running
            running = False

        signal.signal(signal.SIGINT, request_stop)
        signal.signal(signal.SIGTERM, request_stop)
        while running:
            while dpy.pending_events():
                event = dpy.next_event()
                if event.type == X.Expose:
                    window.clear_area(0, 0, 0, 0)
            time.sleep(0.1)
        return 0
    finally:
        if window is not None:
            try:
                window.destroy()
                dpy.sync()
            except Exception:
                pass
        dpy.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError) as exc:
        print(f"Screen Mask : {exc}", file=sys.stderr)
        raise SystemExit(1)
