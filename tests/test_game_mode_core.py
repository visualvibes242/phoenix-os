import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "applications" / "phoenix-game-mode"))
import core


class GamingModeCoreTests(unittest.TestCase):
    def test_default_profiles_are_present(self):
        self.assertEqual([p["id"] for p in core.default_config()["profiles"]], list(core.PROFILE_IDS))

    def test_config_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            data = core.default_config()
            data["profiles"][0]["command"] = "steam --bigpicture"
            core.save_config(path, data)
            self.assertEqual(core.load_config(path)["profiles"][0]["command"], "steam --bigpicture")

    def test_missing_config_uses_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(core.load_config(Path(directory) / "missing.json"), core.default_config())

    def test_corrupt_config_uses_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{", encoding="utf-8")
            self.assertEqual(core.load_config(path), core.default_config())

    def test_invalid_profile_set_rejected(self):
        data = core.default_config()
        data["profiles"].pop()
        with self.assertRaises(ValueError):
            core.validate_config(data)

    def test_duplicate_profile_rejected(self):
        data = core.default_config()
        data["profiles"][1]["id"] = "steam"
        with self.assertRaises(ValueError):
            core.validate_config(data)

    def test_command_parsing_preserves_arguments(self):
        self.assertEqual(
            core.parse_command('"/opt/My Game/game" --fullscreen'),
            ["/opt/My Game/game", "--fullscreen"])

    def test_shell_metacharacters_are_not_interpreted(self):
        self.assertEqual(
            core.parse_command("game; touch /tmp/pwned"),
            ["game;", "touch", "/tmp/pwned"])

    def test_empty_command_rejected(self):
        with self.assertRaises(ValueError):
            core.parse_command("   ")

    def test_missing_executable_rejected(self):
        with self.assertRaises(ValueError):
            core.build_launch_argv("phoenix-nonexistent-command", which=lambda _name: None)

    def test_optional_wrappers_are_applied(self):
        mapping = {
            "game": "/usr/bin/game",
            "gamemoderun": "/usr/bin/gamemoderun",
            "mangohud": "/usr/bin/mangohud",
        }
        argv = core.build_launch_argv("game --arg", True, True, which=mapping.get)
        self.assertEqual(argv, [
            "/usr/bin/gamemoderun", "/usr/bin/mangohud", "/usr/bin/game", "--arg"])

    def test_missing_optional_wrapper_is_reported(self):
        with self.assertRaises(ValueError):
            core.build_launch_argv("game", True, False, which=lambda _name: None)


    def test_cpu_counter_parsing_and_usage(self):
        first = core.parse_cpu_counters("cpu  100 0 50 850 0 0 0 0")
        second = core.parse_cpu_counters("cpu  150 0 70 880 0 0 0 0")
        self.assertEqual(first, (1000, 850))
        self.assertEqual(core.calculate_cpu_percent(first, second), 70.0)
        self.assertIsNone(core.calculate_cpu_percent(None, second))

    def test_memory_status_uses_memavailable(self):
        result = core.parse_memory_status(
            "MemTotal:       8192000 kB\nMemAvailable:   4096000 kB\n")
        self.assertEqual(result["used_mib"], 4000)
        self.assertEqual(result["total_mib"], 8000)
        self.assertEqual(result["percent"], 50.0)

    def test_memory_status_rejects_missing_values(self):
        with self.assertRaises(ValueError):
            core.parse_memory_status("MemTotal: 1000 kB\n")

    def test_temperature_reads_millidegrees(self):
        with tempfile.TemporaryDirectory() as directory:
            sensor = Path(directory) / "class/thermal/thermal_zone0/temp"
            sensor.parent.mkdir(parents=True)
            sensor.write_text("52340", encoding="ascii")
            self.assertEqual(core.read_temperature_celsius(directory), 52.3)

    def test_missing_temperature_is_not_fabricated(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertIsNone(core.read_temperature_celsius(directory))

    def test_process_stat_handles_parentheses_in_command_name(self):
        stat = "321 (game (renderer)) S 100 0 0 0 0 0 0 0 0 0 12 3 0 0 20 0 2 0 98765 0"
        parsed = core.parse_process_stat(stat)
        self.assertEqual(parsed["pid"], 321)
        self.assertEqual(parsed["name"], "game (renderer)")
        self.assertEqual(parsed["ppid"], 100)
        self.assertEqual(parsed["starttime"], 98765)

    def test_process_tree_tracks_descendants(self):
        snapshot = {
            10: {"pid": 10, "ppid": 1, "name": "launcher", "state": "S", "starttime": 100},
            11: {"pid": 11, "ppid": 10, "name": "wrapper", "state": "S", "starttime": 110},
            12: {"pid": 12, "ppid": 11, "name": "game", "state": "R", "starttime": 120},
            20: {"pid": 20, "ppid": 1, "name": "other", "state": "S", "starttime": 200},
        }
        tracked, details = core.collect_process_tree(snapshot, 10)
        self.assertEqual(set(tracked), {10, 11, 12})
        self.assertEqual([item["name"] for item in details], ["launcher", "wrapper", "game"])

    def test_process_tree_retains_reparented_child_and_rejects_pid_reuse(self):
        snapshot = {
            12: {"pid": 12, "ppid": 1, "name": "game", "state": "R", "starttime": 120},
            13: {"pid": 13, "ppid": 1, "name": "new-process", "state": "S", "starttime": 999},
        }
        tracked, details = core.collect_process_tree(snapshot, 10, {12: 120, 13: 130})
        self.assertEqual(tracked, {12: 120})
        self.assertEqual([item["name"] for item in details], ["game"])

    def test_process_stat_rejects_malformed_input(self):
        with self.assertRaises(ValueError):
            core.parse_process_stat("not a process stat")

    def test_old_profile_config_gets_empty_process_names(self):
        data = core.default_config()
        for profile in data["profiles"]:
            profile.pop("process_names")
        validated = core.validate_config(data)
        self.assertTrue(all(p["process_names"] == [] for p in validated["profiles"]))

    def test_process_names_are_normalized_and_deduplicated(self):
        data = core.default_config()
        data["profiles"][1]["process_names"] = [" Game.EXE ", "game.exe"]
        result = core.validate_config(data)
        self.assertEqual(result["profiles"][1]["process_names"], ["game.exe"])

    def test_invalid_process_names_are_rejected(self):
        for value in (["../game"], ["folder\\\\game"], [""], ["x" * 129], ["bad\\x00name"]):
            data = core.default_config()
            data["profiles"][0]["process_names"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                core.validate_config(data)

    def test_profile_process_matching_is_exact_and_checks_executable_aliases(self):
        processes = [
            {"pid": 1, "name": "wine", "exe_name": "RobloxPlayerBeta.exe"},
            {"pid": 2, "name": "roblox-helper", "exe_name": "helper"},
            {"pid": 3, "name": "GameClient", "cmdline_name": "GameClient"},
        ]
        matches = core.match_profile_processes(
            processes, ["robloxplayerbeta.exe", "gameclient"])
        self.assertEqual([item["pid"] for item in matches], [1, 3])
        self.assertEqual(matches[0]["matched_name"], "robloxplayerbeta.exe")

    def test_empty_process_name_list_never_matches(self):
        self.assertEqual(core.match_profile_processes(
            [{"pid": 1, "name": "game"}], []), [])

    def test_new_user_process_match_excludes_baseline_and_other_users(self):
        snapshot = {
            10: {"pid": 10, "starttime": 100, "uid": 1000, "name": "steam"},
            11: {"pid": 11, "starttime": 110, "uid": 1000, "name": "game", "exe_name": "game"},
            12: {"pid": 12, "starttime": 120, "uid": 1001, "name": "game", "exe_name": "game"},
            13: {"pid": 13, "starttime": 130, "uid": 1000, "name": "game", "exe_name": "game"},
        }
        baseline = {10: 100, 11: 110}
        matches = core.match_new_user_processes(snapshot, baseline, ["game"], 1000)
        self.assertEqual([item["pid"] for item in matches], [13])

    def test_new_user_process_match_rejects_reused_pid(self):
        snapshot = {
            11: {"pid": 11, "starttime": 999, "uid": 1000, "name": "game"}
        }
        matches = core.match_new_user_processes(
            snapshot, {11: 110}, ["game"], 1000)
        self.assertEqual([item["pid"] for item in matches], [11])

    def test_notification_focus_restores_previous_false_state(self):
        class Result:
            def __init__(self, returncode=0, stdout="", stderr=""):
                self.returncode, self.stdout, self.stderr = returncode, stdout, stderr
        state = {"exists": True, "value": False}
        calls = []
        def runner(args, **kwargs):
            calls.append(args)
            if "-s" in args:
                state["value"] = args[args.index("-s") + 1] == "true"
                return Result()
            if "-r" in args:
                state["exists"] = False
                state["value"] = None
                return Result()
            if state["exists"]:
                return Result(stdout='Value is "' + str(state["value"]).lower() + '"')
            return Result(returncode=1, stderr="property missing")
        focus = core.XfceNotificationFocus(runner=runner, which=lambda _name: "/usr/bin/xfconf-query")
        self.assertEqual(focus.enable(), "enabled")
        self.assertTrue(state["value"])
        self.assertEqual(focus.restore(), "restored")
        self.assertFalse(state["value"])
        self.assertEqual(len(calls), 4)

    def test_notification_focus_does_not_override_existing_dnd(self):
        class Result:
            returncode = 0
            stdout = 'Value is "true"'
            stderr = ""
        calls = []
        focus = core.XfceNotificationFocus(
            runner=lambda args, **kwargs: calls.append(args) or Result(),
            which=lambda _name: "/usr/bin/xfconf-query")
        self.assertEqual(focus.enable(), "already-enabled")
        self.assertEqual(focus.restore(), "unchanged")
        self.assertEqual(len(calls), 1)

    def test_notification_focus_removes_property_it_created(self):
        class Result:
            def __init__(self, returncode=0, stdout="", stderr=""):
                self.returncode, self.stdout, self.stderr = returncode, stdout, stderr
        state = {"exists": False, "value": None}
        calls = []
        def runner(args, **kwargs):
            calls.append(args)
            if "-r" in args:
                state["exists"] = False
                return Result()
            if "--create" in args:
                state["exists"] = True
                state["value"] = True
                return Result()
            if state["exists"]:
                return Result(stdout='Value is "true"')
            return Result(returncode=1)
        focus = core.XfceNotificationFocus(runner=runner, which=lambda _name: "/usr/bin/xfconf-query")
        self.assertEqual(focus.enable(), "enabled")
        self.assertTrue(state["exists"])
        self.assertEqual(focus.restore(), "restored")
        self.assertFalse(state["exists"])
        self.assertIn("-r", calls[-1])

    def test_notification_focus_preserves_user_change_to_off(self):
        class Result:
            def __init__(self, returncode=0, stdout="", stderr=""):
                self.returncode, self.stdout, self.stderr = returncode, stdout, stderr
        state = {"value": False}
        def runner(args, **kwargs):
            if "-s" in args:
                state["value"] = args[args.index("-s") + 1] == "true"
                return Result()
            return Result(stdout='Value is "' + str(state["value"]).lower() + '"')
        focus = core.XfceNotificationFocus(runner=runner, which=lambda _name: "/usr/bin/xfconf-query")
        self.assertEqual(focus.enable(), "enabled")
        state["value"] = False
        self.assertEqual(focus.restore(), "user-changed")
        self.assertFalse(state["value"])


    def test_game_window_pids_include_exact_game_and_its_helpers(self):
        snapshot = {
            10: {"pid": 10, "ppid": 1, "starttime": 100, "name": "steam"},
            20: {"pid": 20, "ppid": 10, "starttime": 200, "name": "game.exe"},
            21: {"pid": 21, "ppid": 20, "starttime": 210, "name": "game-renderer"},
            22: {"pid": 22, "ppid": 10, "starttime": 220, "name": "overlay"},
        }
        tracked = {10: 100, 20: 200, 21: 210, 22: 220}
        result = core.collect_game_window_pids(
            snapshot, tracked, ["game.exe"])
        self.assertEqual(result, {20, 21})

    def test_game_window_pids_exclude_unconfigured_launcher_and_unrelated_process(self):
        snapshot = {
            10: {"pid": 10, "ppid": 1, "starttime": 100, "name": "steam"},
            20: {"pid": 20, "ppid": 10, "starttime": 200, "name": "unrelated"},
        }
        result = core.collect_game_window_pids(
            snapshot, {10: 100, 20: 200}, [])
        self.assertEqual(result, set())

    def test_game_window_pids_reject_reused_tracked_pid(self):
        snapshot = {
            20: {"pid": 20, "ppid": 1, "starttime": 999, "name": "game.exe"},
        }
        result = core.collect_game_window_pids(
            snapshot, {20: 200}, ["game.exe"])
        self.assertEqual(result, set())

    def test_game_window_pids_reject_reused_delegated_pid(self):
        snapshot = {
            30: {"pid": 30, "ppid": 1, "starttime": 999, "name": "game.exe"},
        }
        result = core.collect_game_window_pids(
            snapshot, {}, [], {30: 300})
        self.assertEqual(result, set())

    def test_game_window_pids_accept_verified_delegated_game_process(self):
        snapshot = {
            30: {"pid": 30, "ppid": 1, "starttime": 300, "name": "game.exe"},
        }
        result = core.collect_game_window_pids(
            snapshot, {}, [], {30: 300})
        self.assertEqual(result, {30})

    def test_performance_policy_keeps_requested_profile_when_metrics_are_safe(self):
        result = core.evaluate_performance_policy(
            "performance",
            {"temperature_c": 70, "memory": {"percent": 60}})
        self.assertEqual(result["requested_profile"], "performance")
        self.assertEqual(result["suggested_profile"], "performance")
        self.assertEqual(result["thermal_state"], "normal")
        self.assertEqual(result["warnings"], [])
        self.assertTrue(result["advisory_only"])

    def test_performance_policy_recommends_economy_at_high_temperature(self):
        result = core.evaluate_performance_policy(
            "performance",
            {"temperature_c": 87, "memory": {"percent": 60}})
        self.assertEqual(result["suggested_profile"], "economy")
        self.assertEqual(result["thermal_state"], "hot")
        self.assertTrue(any("Température élevée" in item for item in result["warnings"]))

    def test_performance_policy_marks_critical_temperature(self):
        result = core.evaluate_performance_policy(
            "balanced",
            {"temperature_c": 96, "memory": {"percent": 60}})
        self.assertEqual(result["suggested_profile"], "economy")
        self.assertEqual(result["thermal_state"], "critical")

    def test_performance_policy_warns_about_memory_pressure(self):
        result = core.evaluate_performance_policy(
            "balanced",
            {"temperature_c": None, "memory": {"percent": 96}})
        self.assertEqual(result["suggested_profile"], "balanced")
        self.assertTrue(any("Mémoire presque saturée" in item for item in result["warnings"]))

    def test_performance_policy_handles_missing_or_invalid_sensors(self):
        result = core.evaluate_performance_policy(
            "economy",
            {"temperature_c": None, "memory": {"percent": "indisponible"}})
        self.assertEqual(result["thermal_state"], "unknown")
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["suggested_profile"], "economy")

    def test_performance_policy_rejects_unknown_profile(self):
        with self.assertRaises(ValueError):
            core.evaluate_performance_policy("turbo", {})

    def test_fullscreen_window_matches_only_tracked_game_pid(self):
        info = {"pid": 42, "fullscreen": True}
        self.assertTrue(core.is_game_fullscreen_window(info, {42, 43}))
        self.assertFalse(core.is_game_fullscreen_window(info, {43}))
        self.assertFalse(core.is_game_fullscreen_window(
            {"pid": 42, "fullscreen": False}, {42}))

    def test_fullscreen_window_rejects_missing_or_invalid_pid(self):
        for info in (None, {}, {"pid": None, "fullscreen": True},
                     {"pid": True, "fullscreen": True},
                     {"pid": -1, "fullscreen": True}):
            with self.subTest(info=info):
                self.assertFalse(core.is_game_fullscreen_window(info, {1, 42}))

    def test_fullscreen_focus_enables_once_and_restores_on_exit(self):
        class Focus:
            def __init__(self):
                self.calls = []
            def enable(self):
                self.calls.append("enable")
                return "enabled"
            def restore(self):
                self.calls.append("restore")
                return "restored"
        focus = Focus()
        window = {"pid": 42, "fullscreen": True}
        controller = core.FullscreenNotificationFocus(focus, lambda: window)
        self.assertEqual(controller.update({42}), ("entered", "enabled"))
        self.assertIsNone(controller.update({42}))
        self.assertEqual(focus.calls, ["enable"])
        window["fullscreen"] = False
        self.assertEqual(controller.update({42}), ("left", "restored"))
        self.assertFalse(controller.active)
        self.assertEqual(focus.calls, ["enable", "restore"])

    def test_fullscreen_focus_restores_when_active_window_changes_to_other_pid(self):
        class Focus:
            def __init__(self):
                self.calls = []
            def enable(self):
                self.calls.append("enable")
                return "enabled"
            def restore(self):
                self.calls.append("restore")
                return "restored"
        focus = Focus()
        window = {"pid": 42, "fullscreen": True}
        controller = core.FullscreenNotificationFocus(focus, lambda: window)
        controller.update({42})
        window["pid"] = 99
        self.assertEqual(controller.update({42}), ("left", "restored"))
        self.assertEqual(focus.calls, ["enable", "restore"])

    def test_fullscreen_focus_fails_closed_when_window_metadata_is_missing(self):
        class Focus:
            def __init__(self):
                self.calls = []
            def enable(self):
                self.calls.append("enable")
                return "enabled"
            def restore(self):
                self.calls.append("restore")
                return "restored"
        focus = Focus()
        window = {"pid": 42, "fullscreen": True}
        controller = core.FullscreenNotificationFocus(focus, lambda: window)
        controller.update({42})
        window.clear()
        self.assertEqual(controller.update({42}), ("left", "restored"))
        self.assertEqual(focus.calls, ["enable", "restore"])

    def test_fullscreen_focus_reader_exception_fails_closed(self):
        class Focus:
            def __init__(self):
                self.calls = []
            def enable(self):
                self.calls.append("enable")
                return "enabled"
            def restore(self):
                self.calls.append("restore")
                return "restored"
        focus = Focus()
        responses = iter([{"pid": 42, "fullscreen": True}, RuntimeError("X11 unavailable")])
        def reader():
            value = next(responses)
            if isinstance(value, Exception):
                raise value
            return value
        controller = core.FullscreenNotificationFocus(focus, reader)
        controller.update({42})
        self.assertEqual(controller.update({42}), ("left", "restored"))
        self.assertEqual(focus.calls, ["enable", "restore"])

    def test_fullscreen_focus_retries_after_enable_error(self):
        class Focus:
            def __init__(self):
                self.calls = 0
            def enable(self):
                self.calls += 1
                if self.calls == 1:
                    raise RuntimeError("xfconf unavailable")
                return "enabled"
            def restore(self):
                return "restored"
        focus = Focus()
        controller = core.FullscreenNotificationFocus(
            focus, lambda: {"pid": 42, "fullscreen": True})
        self.assertEqual(controller.update({42}), ("enter-error", "xfconf unavailable"))
        self.assertEqual(controller.update({42}), ("entered", "enabled"))
        self.assertEqual(focus.calls, 2)

    def test_fullscreen_focus_stop_restores_and_resets_state(self):
        class Focus:
            def __init__(self):
                self.calls = []
            def enable(self):
                self.calls.append("enable")
                return "enabled"
            def restore(self):
                self.calls.append("restore")
                return "restored"
        focus = Focus()
        controller = core.FullscreenNotificationFocus(
            focus, lambda: {"pid": 42, "fullscreen": True})
        controller.update({42})
        self.assertEqual(controller.stop(), "restored")
        self.assertFalse(controller.active)
        self.assertEqual(focus.calls, ["enable", "restore"])

    def test_config_path_respects_xdg(self):
        self.assertEqual(
            core.config_path_from_env({"XDG_CONFIG_HOME": "/tmp/config"}),
            "/tmp/config/phoenix-os/gaming-mode.json")


    def test_performance_capability_detection_reads_cpu_governors(self):
        with tempfile.TemporaryDirectory() as directory:
            cpu = Path(directory) / "devices/system/cpu/cpu0/cpufreq"
            cpu.mkdir(parents=True)
            (cpu / "scaling_governor").write_text("powersave", encoding="ascii")
            (cpu / "scaling_available_governors").write_text(
                "performance powersave schedutil", encoding="ascii")
            result = core.detect_performance_capabilities(
                directory, which=lambda _name: None,
                access=lambda _path, _mode: True)
        self.assertEqual(result["selected_backend"], "cpufreq")
        self.assertEqual(result["cpufreq"][0]["current"], "powersave")
        self.assertTrue(result["cpufreq"][0]["writable"])

    def test_performance_capability_detection_handles_missing_interfaces(self):
        with tempfile.TemporaryDirectory() as directory:
            result = core.detect_performance_capabilities(
                directory, which=lambda _name: None)
        self.assertIsNone(result["selected_backend"])
        self.assertFalse(result["gamemode"]["available"])

    def test_power_profiles_backend_takes_precedence_over_cpufreq(self):
        with tempfile.TemporaryDirectory() as directory:
            cpu = Path(directory) / "devices/system/cpu/cpu0/cpufreq"
            cpu.mkdir(parents=True)
            (cpu / "scaling_governor").write_text("powersave", encoding="ascii")
            (cpu / "scaling_available_governors").write_text(
                "performance powersave schedutil", encoding="ascii")
            result = core.detect_performance_capabilities(
                directory, which=lambda name: "/usr/bin/powerprofilesctl"
                if name == "powerprofilesctl" else None,
                access=lambda _path, _mode: True,
                runner=lambda *args, **kwargs: type(
                    "Result", (), {"returncode": 0, "stdout": "balanced\n"})())
        self.assertEqual(result["selected_backend"], "power-profiles-daemon")
        self.assertEqual(result["power_profiles"]["current"], "balanced")

    def test_performance_plan_uses_only_selected_backend(self):
        capabilities = {
            "selected_backend": "power-profiles-daemon",
            "power_profiles": {"available": True, "current": "balanced"},
            "cpufreq": [{"cpu": "cpu0", "writable": True,
                         "available": ["performance"]}],
        }
        plan = core.build_performance_plan("performance", capabilities)
        self.assertEqual(len(plan["actions"]), 1)
        self.assertEqual(plan["actions"][0]["target"], "performance")
        self.assertEqual(plan["actions"][0]["backend"], "power-profiles-daemon")
        self.assertFalse(plan["apply_supported"])

    def test_performance_plan_checks_governor_support_and_permissions(self):
        capabilities = {
            "selected_backend": "cpufreq",
            "cpufreq": [
                {"cpu": "cpu0", "writable": True, "available": ["schedutil"]},
                {"cpu": "cpu1", "writable": False, "available": ["performance"]},
            ],
            "power_profiles": {"available": False},
        }
        plan = core.build_performance_plan("balanced", capabilities)
        self.assertEqual(plan["actions"], [])
        self.assertTrue(any("application globale refusée" in item
                            for item in plan["warnings"]))

    def test_performance_plan_never_claims_to_apply(self):
        plan = core.build_performance_plan("economy", {
            "selected_backend": None, "power_profiles": {"available": False}})
        self.assertFalse(plan["apply_supported"])
        self.assertTrue(plan["advisory_only"])
        self.assertEqual(plan["actions"], [])


    def test_unverified_power_profiles_daemon_proposes_no_action(self):
        plan = core.build_performance_plan("performance", {
            "selected_backend": "power-profiles-daemon",
            "power_profiles": {"available": True, "current": None},
            "cpufreq": [{"cpu": "cpu0", "writable": True,
                         "available": ["performance"]}],
        })
        self.assertEqual(plan["actions"], [])
        self.assertTrue(plan["warnings"])


    def _make_fake_cpufreq(self, directory, current="powersave",
                           available="performance powersave schedutil"):
        root = Path(directory) / "sys"
        governor_dir = root / "devices/system/cpu/cpu0/cpufreq"
        governor_dir.mkdir(parents=True)
        (governor_dir / "scaling_governor").write_text(current, encoding="ascii")
        (governor_dir / "scaling_available_governors").write_text(
            available, encoding="ascii")
        return root, governor_dir / "scaling_governor"

    def test_cpu_governor_session_applies_and_restores_original_value(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory)
            state = Path(directory) / "state/performance.json"
            session = core.CpuGovernorSession(
                state, root, access=lambda _path, _mode: True,
                which=lambda _name: None)
            result = session.apply("performance")
            self.assertEqual(result["status"], "active")
            self.assertEqual(governor.read_text(encoding="ascii").strip(), "performance")
            self.assertTrue(state.exists())
            self.assertEqual(session.restore()["status"], "restored")
            self.assertEqual(governor.read_text(encoding="ascii").strip(), "powersave")
            self.assertFalse(state.exists())

    def test_cpu_governor_restore_preserves_external_user_change(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory)
            state = Path(directory) / "state/performance.json"
            session = core.CpuGovernorSession(
                state, root, access=lambda _path, _mode: True,
                which=lambda _name: None)
            session.apply("performance")
            governor.write_text("schedutil", encoding="ascii")
            result = session.restore()
            self.assertEqual(result["status"], "needs-review")
            self.assertEqual(result["conflicts"], ["cpu0"])
            self.assertEqual(governor.read_text(encoding="ascii").strip(), "schedutil")
            self.assertTrue(state.exists())

    def test_cpu_governor_apply_refuses_without_write_permission(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory)
            session = core.CpuGovernorSession(
                Path(directory) / "state.json", root,
                access=lambda _path, _mode: False, which=lambda _name: None)
            with self.assertRaises(RuntimeError):
                session.apply("performance")
            self.assertEqual(governor.read_text(encoding="ascii"), "powersave")
            self.assertFalse(session.has_pending_session())

    def test_cpu_governor_apply_refuses_when_power_profiles_daemon_is_selected(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory)
            session = core.CpuGovernorSession(
                Path(directory) / "state.json", root,
                access=lambda _path, _mode: True,
                which=lambda name: "/usr/bin/powerprofilesctl"
                if name == "powerprofilesctl" else None)
            with self.assertRaises(RuntimeError):
                session.apply("performance")
            self.assertEqual(governor.read_text(encoding="ascii"), "powersave")

    def test_cpu_governor_apply_refuses_second_pending_transaction(self):
        with tempfile.TemporaryDirectory() as directory:
            root, _governor = self._make_fake_cpufreq(directory)
            session = core.CpuGovernorSession(
                Path(directory) / "state.json", root,
                access=lambda _path, _mode: True, which=lambda _name: None)
            session.apply("performance")
            with self.assertRaises(RuntimeError):
                session.apply("economy")

    def test_cpu_governor_restore_handles_already_restored_value(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory)
            state = Path(directory) / "state.json"
            session = core.CpuGovernorSession(
                state, root, access=lambda _path, _mode: True,
                which=lambda _name: None)
            session.apply("performance")
            governor.write_text("powersave", encoding="ascii")
            result = session.restore()
            self.assertEqual(result["status"], "restored")
            self.assertFalse(state.exists())

    def test_cpu_governor_restore_rejects_invalid_state_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory)
            state = Path(directory) / "state.json"
            state.write_text(json.dumps({
                "version": 1, "backend": "cpufreq",
                "entries": [{"cpu": "../../etc", "original": "powersave",
                             "target": "performance"}]}), encoding="utf-8")
            session = core.CpuGovernorSession(
                state, root, access=lambda _path, _mode: True)
            with self.assertRaises(ValueError):
                session.restore()
            self.assertEqual(governor.read_text(encoding="ascii"), "powersave")



    def test_cpu_governor_recovery_inspection_is_read_only_and_reports_restorable_values(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory, current="performance")
            state = Path(directory) / "state.json"
            state.write_text(json.dumps({
                "version": 1, "status": "prepared", "profile": "performance",
                "backend": "cpufreq",
                "entries": [{"cpu": "cpu0", "original": "powersave",
                             "target": "performance"}],
            }), encoding="utf-8")
            session = core.CpuGovernorSession(state, root, access=lambda _path, _mode: True)
            before = state.read_text(encoding="utf-8")
            result = session.inspect_pending_session()
            self.assertEqual(result["status"], "recovery-available")
            self.assertEqual(result["restorable"], 1)
            self.assertEqual(governor.read_text(encoding="ascii").strip(), "performance")
            self.assertEqual(state.read_text(encoding="utf-8"), before)

    def test_cpu_governor_recovery_inspection_preserves_external_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory, current="schedutil")
            state = Path(directory) / "state.json"
            state.write_text(json.dumps({
                "version": 1, "status": "active", "profile": "performance",
                "backend": "cpufreq",
                "entries": [{"cpu": "cpu0", "original": "powersave",
                             "target": "performance"}],
            }), encoding="utf-8")
            session = core.CpuGovernorSession(state, root, access=lambda _path, _mode: True)
            result = session.inspect_pending_session()
            self.assertEqual(result["status"], "needs-review")
            self.assertEqual(result["conflicts"], ["cpu0"])
            self.assertEqual(governor.read_text(encoding="ascii").strip(), "schedutil")

    def test_cpu_governor_recovery_inspection_reports_already_restored(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory, current="powersave")
            state = Path(directory) / "state.json"
            state.write_text(json.dumps({
                "version": 1, "status": "prepared", "profile": "performance",
                "backend": "cpufreq",
                "entries": [{"cpu": "cpu0", "original": "powersave",
                             "target": "performance"}],
            }), encoding="utf-8")
            session = core.CpuGovernorSession(state, root)
            result = session.inspect_pending_session()
            self.assertEqual(result["status"], "already-restored")
            self.assertEqual(result["already_original"], 1)
            self.assertEqual(governor.read_text(encoding="ascii").strip(), "powersave")

    def test_cpu_governor_recovery_inspection_rejects_unhashable_governor_values(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory)
            state = Path(directory) / "state.json"
            state.write_text(json.dumps({
                "version": 1, "status": "active", "profile": "performance",
                "backend": "cpufreq",
                "entries": [{"cpu": "cpu0", "original": [], "target": {}}],
            }), encoding="utf-8")
            session = core.CpuGovernorSession(state, root)
            result = session.inspect_pending_session()
            self.assertEqual(result["status"], "needs-review")
            self.assertEqual(governor.read_text(encoding="ascii").strip(), "powersave")

    def test_cpu_governor_recovery_inspection_rejects_corrupt_state_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(directory)
            state = Path(directory) / "state.json"
            state.write_text("{", encoding="utf-8")
            session = core.CpuGovernorSession(state, root)
            result = session.inspect_pending_session()
            self.assertEqual(result["status"], "invalid")
            self.assertEqual(governor.read_text(encoding="ascii").strip(), "powersave")
            self.assertEqual(state.read_text(encoding="utf-8"), "{")

    def test_cpu_governor_restore_recovers_prepared_transaction_after_interruption(self):
        with tempfile.TemporaryDirectory() as directory:
            root, governor = self._make_fake_cpufreq(
                directory, current="performance")
            state = Path(directory) / "state.json"
            state.write_text(json.dumps({
                "version": 1, "status": "prepared", "profile": "performance",
                "backend": "cpufreq",
                "entries": [{"cpu": "cpu0", "original": "powersave",
                             "target": "performance"}],
            }), encoding="utf-8")
            session = core.CpuGovernorSession(
                state, root, access=lambda _path, _mode: True)
            result = session.restore()
            self.assertEqual(result["status"], "restored")
            self.assertEqual(governor.read_text(encoding="ascii").strip(), "powersave")
            self.assertFalse(state.exists())


if __name__ == "__main__":
    unittest.main()
