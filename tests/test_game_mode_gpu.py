import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-game-mode"))
import core


class GamingModeGpuTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.device = self.root / "class/drm/card0/device"
        self.device.mkdir(parents=True)
        (self.device / "vendor").write_text("0x8086\n", encoding="ascii")
        (self.device / "device").write_text("0x9b41\n", encoding="ascii")
        driver = self.root / "bus/pci/drivers/i915"
        driver.mkdir(parents=True)
        (self.device / "driver").symlink_to(driver)

    def tearDown(self):
        self.temp.cleanup()

    def test_detects_intel_drm_device_and_driver(self):
        result = core.read_gpu_status(str(self.root))
        self.assertTrue(result["detected"])
        self.assertEqual(result["devices"][0]["vendor_id"], "0x8086")
        self.assertEqual(result["devices"][0]["driver"], "i915")

    def test_reads_engine_counters_and_memory(self):
        engine = self.device.parent / "engine/render"
        engine.mkdir(parents=True)
        (engine / "busy").write_text("1000000000\n", encoding="ascii")
        (self.device / "mem_info_gtt_used").write_text("2097152\n", encoding="ascii")
        (self.device / "mem_info_gtt_total").write_text("8388608\n", encoding="ascii")
        item = core.read_gpu_status(str(self.root))["devices"][0]
        self.assertEqual(item["engines"]["render"]["busy_ns"], 1000000000)
        self.assertEqual(item["memory"]["gtt_used_bytes"], 2097152)

    def test_missing_drm_devices_is_explicit(self):
        empty = self.root / "empty"
        empty.mkdir()
        result = core.read_gpu_status(str(empty))
        self.assertFalse(result["detected"])
        self.assertEqual(result["devices"], [])

    def test_malformed_counters_are_ignored(self):
        engine = self.device.parent / "engine/render"
        engine.mkdir(parents=True)
        (engine / "busy").write_text("unknown\n", encoding="ascii")
        self.assertEqual(core.read_gpu_status(str(self.root))["devices"][0]["engines"], {})


    def test_detect_graphics_renderers_flags_llvmpipe_and_lavapipe(self):
        original = core._run_graphics_probe
        def fake_probe(command, args):
            if command == "glxinfo":
                return {"available": True, "reason": "ok", "output":
                        "OpenGL vendor string: Mesa\nOpenGL renderer string: llvmpipe (LLVM 19)\nOpenGL version string: 4.5"}
            return {"available": True, "reason": "ok", "output":
                    "deviceName = llvmpipe (LLVM 19)\ndriverName = llvmpipe"}
        core._run_graphics_probe = fake_probe
        try:
            result = core.detect_graphics_renderers()
        finally:
            core._run_graphics_probe = original
        self.assertTrue(result["opengl"]["software_renderer"])
        self.assertTrue(result["vulkan"]["software_renderer"])
        self.assertEqual(result["opengl"]["renderer"], "llvmpipe (LLVM 19)")

    def test_detect_graphics_renderers_does_not_assume_missing_tools_are_software(self):
        original = core._run_graphics_probe
        core._run_graphics_probe = lambda command, args: {
            "available": False, "reason": "outil absent", "output": ""}
        try:
            result = core.detect_graphics_renderers()
        finally:
            core._run_graphics_probe = original
        self.assertIsNone(result["opengl"]["software_renderer"])
        self.assertIsNone(result["vulkan"]["software_renderer"])


    def test_detect_graphics_renderers_recognizes_hardware_renderer(self):
        original = core._run_graphics_probe
        def fake_probe(command, args):
            if command == "glxinfo":
                return {"available": True, "reason": "ok", "output":
                        "OpenGL vendor string: Intel\\nOpenGL renderer string: Mesa Intel UHD Graphics\\nOpenGL version string: 4.6"}
            return {"available": True, "reason": "ok", "output":
                    "deviceName = Intel UHD Graphics\\ndriverName = Intel"}
        core._run_graphics_probe = fake_probe
        try:
            result = core.detect_graphics_renderers()
        finally:
            core._run_graphics_probe = original
        self.assertFalse(result["opengl"]["software_renderer"])
        self.assertFalse(result["vulkan"]["software_renderer"])
        self.assertIn("Intel UHD", result["opengl"]["renderer"])


    def test_graphics_probe_preserves_stdout_and_stderr_line_boundaries(self):
        completed = SimpleNamespace(returncode=0, stdout="OpenGL vendor string: Intel",
                                     stderr="OpenGL renderer string: Intel UHD")
        with patch.object(core.shutil, "which", return_value="/usr/bin/glxinfo"), \\
             patch.object(core.subprocess, "run", return_value=completed) as run:
            result = core._run_graphics_probe("glxinfo", ["-B"])
        self.assertEqual(result["output"],
                         "OpenGL vendor string: Intel\\nOpenGL renderer string: Intel UHD")
        self.assertTrue(result["available"])
        self.assertEqual(run.call_args.args[0], ["/usr/bin/glxinfo", "-B"])

    def test_format_mib(self):
        self.assertEqual(core.format_mib(1048576), 1)
        self.assertIsNone(core.format_mib(-1))


if __name__ == "__main__":
    unittest.main()
