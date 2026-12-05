#!/usr/bin/env python3
"""Independent timed rollback helper for Phoenix X11 display changes."""
import json
import os
import subprocess
import sys
import time


def main():
    if len(sys.argv) != 2:
        return 2
    state_path = sys.argv[1]
    try:
        with open(state_path, encoding="utf-8") as handle:
            state = json.load(handle)
        decision_path = state["decision_path"]
        result_path = state["result_path"]
        ready_path = state["ready_path"]
        deadline = float(state["deadline"])
        with open(ready_path, "w", encoding="ascii") as ready:
            ready.write("ready")
        decision = None
        while time.time() < deadline:
            try:
                with open(decision_path, encoding="ascii") as handle:
                    decision = handle.read().strip()
                break
            except FileNotFoundError:
                time.sleep(0.2)

        if decision is None:
            try:
                with open(decision_path, encoding="ascii") as handle:
                    late_decision = handle.read().strip()
                if (
                    late_decision == "keep"
                    and os.path.getmtime(decision_path) <= deadline
                ):
                    decision = "keep"
                elif late_decision == "revert":
                    decision = "revert"
            except FileNotFoundError:
                pass

        if decision == "keep":
            outcome = {"status": "kept"}
        elif decision == "revert":
            outcome = _restore(state["restore_argv"])
        else:
            outcome = _restore(state["restore_argv"])

        temporary = result_path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(outcome, handle)
        os.replace(temporary, result_path)
        return 0 if outcome.get("ok", outcome.get("status") == "kept") else 1
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        return 1
    finally:
        for path in (
            locals().get("state_path"),
            locals().get("ready_path"),
            locals().get("decision_path"),
        ):
            if path:
                try:
                    os.unlink(path)
                except FileNotFoundError:
                    pass


def _restore(argv):
    try:
        result = subprocess.run(
            argv, check=False, capture_output=True, text=True, timeout=8
        )
        if result.returncode == 0:
            return {"ok": True, "status": "restored"}
        return {
            "ok": False,
            "status": "restore_failed",
            "error": result.stderr.strip() or "xrandr could not restore the previous layout",
        }
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"ok": False, "status": "restore_failed", "error": str(error)}


if __name__ == "__main__":
    raise SystemExit(main())
