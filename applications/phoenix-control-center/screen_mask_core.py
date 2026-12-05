"""Pure geometry and EWMH helpers for the Phoenix Screen Mask prototype.

This module deliberately has no X server, GTK, or system-command dependency.
"""
from __future__ import annotations

import re

MAX_EDGE_FRACTION = 0.40
EDGES = ("left", "right", "top", "bottom")
ACTIVE_MODE_RE = re.compile(
    r"^\S+ connected(?: primary)?\s+(\d+)x(\d+)([+-]\d+)([+-]\d+)",
    re.MULTILINE,
)


def parse_active_outputs(xrandr_output: str) -> list[tuple[int, int, int, int]]:
    """Return active connected outputs as (width, height, x, y)."""
    return [tuple(map(int, match)) for match in ACTIVE_MODE_RE.findall(xrandr_output)]


def validate_single_output(
    outputs: list[tuple[int, int, int, int]], root_width: int, root_height: int
) -> None:
    if len(outputs) != 1 or outputs[0] != (root_width, root_height, 0, 0):
        raise ValueError(
            "Une seule sortie active doit couvrir exactement tout le bureau "
            "X11 depuis (0, 0)."
        )


def max_band_size(edge: str, width: int, height: int) -> int:
    if edge not in EDGES:
        raise ValueError(f"Bord invalide : {edge}")
    if width <= 0 or height <= 0:
        raise ValueError("Les dimensions du bureau doivent être positives.")
    dimension = width if edge in ("left", "right") else height
    return int(dimension * MAX_EDGE_FRACTION)


def validate_band_size(edge: str, size: int, width: int, height: int) -> None:
    limit = max_band_size(edge, width, height)
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0 or size > limit:
        raise ValueError(f"Taille refusée : choisir entre 1 et {limit} pixels.")


def expected_workarea(
    baseline: tuple[int, int, int, int], edge: str, size: int
) -> tuple[int, int, int, int]:
    if edge not in EDGES:
        raise ValueError(f"Bord invalide : {edge}")
    x, y, width, height = baseline
    if min(width, height) <= 0 or size <= 0:
        raise ValueError("Zone de travail ou bande invalide.")
    if edge == "left":
        result = (x + size, y, width - size, height)
    elif edge == "right":
        result = (x, y, width - size, height)
    elif edge == "top":
        result = (x, y + size, width, height - size)
    else:
        result = (x, y, width, height - size)
    if result[2] <= 0 or result[3] <= 0:
        raise ValueError("La zone de travail restante serait invalide.")
    return result


def build_struts(edge: str, size: int, width: int, height: int) -> list[int]:
    """Build the 12 CARDINAL values required by _NET_WM_STRUT_PARTIAL."""
    validate_band_size(edge, size, width, height)
    if edge == "left":
        return [size, 0, 0, 0, 0, height - 1, 0, 0, 0, 0, 0, 0]
    if edge == "right":
        return [0, size, 0, 0, 0, 0, 0, height - 1, 0, 0, 0, 0]
    if edge == "top":
        return [0, 0, size, 0, 0, 0, 0, 0, 0, width - 1, 0, 0]
    return [0, 0, 0, size, 0, 0, 0, 0, 0, 0, 0, width - 1]


def window_geometry(
    edge: str, size: int, width: int, height: int
) -> tuple[int, int, int, int]:
    validate_band_size(edge, size, width, height)
    if edge == "left":
        return 0, 0, size, height
    if edge == "right":
        return width - size, 0, size, height
    if edge == "top":
        return 0, 0, width, size
    return 0, height - size, width, size
