"""Unit tests for pure Screen Mask geometry/EWMH calculations."""
import sys
import unittest
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-control-center")
)

from screen_mask_core import (
    build_struts,
    expected_workarea,
    max_band_size,
    parse_active_outputs,
    validate_band_size,
    validate_single_output,
    window_geometry,
)


class ParseActiveOutputsTests(unittest.TestCase):
    def test_parses_one_active_primary_output(self):
        sample = "eDP-1 connected primary 1366x768+0+0 (normal left inverted right x axis y axis)\n"
        self.assertEqual(parse_active_outputs(sample), [(1366, 768, 0, 0)])

    def test_parses_non_primary_and_negative_coordinates(self):
        sample = "HDMI-1 connected 1920x1080-1920+0 (normal left inverted right x axis y axis)\n"
        self.assertEqual(parse_active_outputs(sample), [(1920, 1080, -1920, 0)])

    def test_ignores_disconnected_and_connected_without_active_mode(self):
        sample = (
            "HDMI-1 disconnected (normal left inverted right x axis y axis)\n"
            "DP-1 connected (normal left inverted right x axis y axis)\n"
        )
        self.assertEqual(parse_active_outputs(sample), [])

    def test_parses_multiple_active_outputs(self):
        sample = (
            "eDP-1 connected primary 1366x768+0+0 (normal left inverted right x axis y axis)\n"
            "HDMI-1 connected 1920x1080+1366+0 (normal left inverted right x axis y axis)\n"
        )
        self.assertEqual(
            parse_active_outputs(sample),
            [(1366, 768, 0, 0), (1920, 1080, 1366, 0)],
        )


class OutputSafetyTests(unittest.TestCase):
    def test_accepts_exact_single_root_output(self):
        validate_single_output([(1366, 768, 0, 0)], 1366, 768)

    def test_rejects_no_output(self):
        with self.assertRaises(ValueError):
            validate_single_output([], 1366, 768)

    def test_rejects_multiple_outputs(self):
        with self.assertRaises(ValueError):
            validate_single_output(
                [(1366, 768, 0, 0), (1920, 1080, 1366, 0)], 3286, 1080
            )

    def test_rejects_output_not_covering_root(self):
        with self.assertRaises(ValueError):
            validate_single_output([(1366, 768, 100, 0)], 1366, 768)


class BandValidationTests(unittest.TestCase):
    def test_maximum_band_size_uses_width_for_vertical_edges(self):
        self.assertEqual(max_band_size("right", 1366, 768), 546)

    def test_maximum_band_size_uses_height_for_horizontal_edges(self):
        self.assertEqual(max_band_size("top", 1366, 768), 307)

    def test_accepts_valid_size(self):
        validate_band_size("right", 160, 1366, 768)

    def test_rejects_zero_negative_and_too_large_size(self):
        for size in (0, -1, 547):
            with self.subTest(size=size), self.assertRaises(ValueError):
                validate_band_size("right", size, 1366, 768)

    def test_rejects_unknown_edge(self):
        with self.assertRaises(ValueError):
            validate_band_size("center", 100, 1366, 768)


class WorkareaTests(unittest.TestCase):
    def test_expected_workarea_for_each_edge(self):
        baseline = (0, 0, 1366, 768)
        expected = {
            "left": (160, 0, 1206, 768),
            "right": (0, 0, 1206, 768),
            "top": (0, 160, 1366, 608),
            "bottom": (0, 0, 1366, 608),
        }
        for edge, result in expected.items():
            with self.subTest(edge=edge):
                self.assertEqual(expected_workarea(baseline, edge, 160), result)

    def test_preserves_existing_workarea_offsets(self):
        self.assertEqual(
            expected_workarea((20, 30, 1300, 700), "right", 100),
            (20, 30, 1200, 700),
        )

    def test_rejects_band_that_consumes_entire_workarea(self):
        with self.assertRaises(ValueError):
            expected_workarea((0, 0, 100, 100), "right", 100)


class StrutAndWindowGeometryTests(unittest.TestCase):
    def test_strut_has_twelve_cardinals_for_each_edge(self):
        for edge in ("left", "right", "top", "bottom"):
            with self.subTest(edge=edge):
                self.assertEqual(len(build_struts(edge, 100, 1000, 800)), 12)

    def test_right_edge_strut_and_window(self):
        self.assertEqual(
            build_struts("right", 160, 1366, 768),
            [0, 160, 0, 0, 0, 0, 0, 767, 0, 0, 0, 0],
        )
        self.assertEqual(window_geometry("right", 160, 1366, 768), (1206, 0, 160, 768))

    def test_left_edge_strut_and_window(self):
        self.assertEqual(
            build_struts("left", 160, 1366, 768),
            [160, 0, 0, 0, 0, 767, 0, 0, 0, 0, 0, 0],
        )
        self.assertEqual(window_geometry("left", 160, 1366, 768), (0, 0, 160, 768))

    def test_top_edge_strut_and_window(self):
        self.assertEqual(
            build_struts("top", 100, 1366, 768),
            [0, 0, 100, 0, 0, 0, 0, 0, 0, 1365, 0, 0],
        )
        self.assertEqual(window_geometry("top", 100, 1366, 768), (0, 0, 1366, 100))

    def test_bottom_edge_strut_and_window(self):
        self.assertEqual(
            build_struts("bottom", 100, 1366, 768),
            [0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 1365],
        )
        self.assertEqual(
            window_geometry("bottom", 100, 1366, 768), (0, 668, 1366, 100)
        )


if __name__ == "__main__":
    unittest.main()
