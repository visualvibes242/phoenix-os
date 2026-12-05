import os
import signal
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-game-mode"))
import core


def process_stat(pid, starttime):
    fields = ["S", "1"] + ["0"] * 17 + [str(starttime)]
    return "{} (phoenix-launcher) {}\n".format(pid, " ".join(fields))


class GamingModeStopLauncherTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.proc_root = Path(self.directory.name)
        self.pid = 43210
        self.expected_starttime = 987654
        process_dir = self.proc_root / str(self.pid)
        process_dir.mkdir()
        (process_dir / "stat").write_text(
            process_stat(self.pid, self.expected_starttime), encoding="ascii")
        self.signals = []

    def tearDown(self):
        self.directory.cleanup()

    def fake_pidfd_open(self, pid, flags):
        self.assertEqual(pid, self.pid)
        self.assertEqual(flags, 0)
        return os.open("/dev/null", os.O_RDONLY)

    def fake_send_signal(self, pidfd, sig, siginfo, flags):
        self.signals.append((pidfd, sig, siginfo, flags))

    def test_sends_sigterm_only_when_pid_and_starttime_match(self):
        result = core.terminate_process_if_identity(
            self.pid, self.expected_starttime, str(self.proc_root),
            self.fake_pidfd_open, self.fake_send_signal)
        self.assertEqual(result, "signalled")
        self.assertEqual(len(self.signals), 1)
        self.assertEqual(self.signals[0][1], signal.SIGTERM)

    def test_refuses_reused_pid_with_different_starttime(self):
        result = core.terminate_process_if_identity(
            self.pid, self.expected_starttime + 1, str(self.proc_root),
            self.fake_pidfd_open, self.fake_send_signal)
        self.assertEqual(result, "identity-mismatch")
        self.assertEqual(self.signals, [])

    def test_refuses_when_pidfd_support_is_unavailable(self):
        with mock.patch.object(core.os, "pidfd_open", None):
            with mock.patch.object(core.signal, "pidfd_send_signal", None):
                result = core.terminate_process_if_identity(
                    self.pid, self.expected_starttime, str(self.proc_root))
        self.assertEqual(result, "unsupported")

    def test_does_not_signal_when_process_has_disappeared(self):
        (self.proc_root / str(self.pid) / "stat").unlink()
        result = core.terminate_process_if_identity(
            self.pid, self.expected_starttime, str(self.proc_root),
            self.fake_pidfd_open, self.fake_send_signal)
        self.assertEqual(result, "already-exited")
        self.assertEqual(self.signals, [])


    def test_helper_uses_pidfd_and_never_targets_process_groups(self):
        source = (Path(__file__).resolve().parents[1] /
                  "applications/phoenix-game-mode/core.py").read_text(encoding="utf-8")
        self.assertIn('getattr(os, "pidfd_open", None)', source)
        self.assertIn('getattr(signal, "pidfd_send_signal", None)', source)
        self.assertIn("signal.SIGTERM", source)
        self.assertNotIn("os.killpg", source)


if __name__ == "__main__":
    unittest.main()
