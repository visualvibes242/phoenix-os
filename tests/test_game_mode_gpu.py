import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-game-mode"))
import core


class GamingModeGpuTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.device = self.root / "class/drm/card0/device"
        self.device.mkdir(parents=True)
        (self.device / "vendor").write_text("0x8086\\n", encoding="ascii")
        (self.device / "device").write_text("0x9b41\\n", encoding="ascii")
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
        (engine / "busy").write_text("1000000000\\n", encoding="ascii")
        (self.device / "mem_info_gtt_used").write_text("2097152\\n", encoding="ascii")
        (self.device / "mem_info_gtt_total").write_text("8388608\\n", encoding="ascii")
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
        (engine / "busy").write_text("unknown\\n", encoding="ascii")
        self.assertEqual(core.read_gpu_status(str(self.root))["devices"][0]["engines"], {})

    def test_format_mib(self):
        self.assertEqual(core.format_mib(1048576), 1)
        self.assertIsNone(core.format_mib(-1))


if __name__ == "__main__":
    unittest.main()
