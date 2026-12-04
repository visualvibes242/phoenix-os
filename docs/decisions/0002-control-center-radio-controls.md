# Decision 0002: Safe radio controls in Phoenix Control Center

- **Status:** Accepted for prototype; runtime validation pending.
- **Date:** 2026-12-05

## Context

The Control Center needs useful Wi-Fi and Bluetooth quick controls without turning a desktop application into a privileged command runner.

## Decision

1. Read system state through NetworkManager and BlueZ D-Bus APIs.
2. Request radio state changes through the same native APIs, from the logged-in user session.
3. Require a clear confirmation dialog before every state-changing action.
4. Let the system's D-Bus service policy and PolicyKit authorization determine whether the action is permitted.
5. Display authorization and service errors; never retry with root, `sudo`, a shell, or an alternate privileged path.
6. Do not introduce a custom root daemon or Polkit helper for these radio controls.
7. Keep audio, brightness and power actions separate until their APIs, permissions and failure modes are reviewed.

## Consequences and limitations

- A request may be denied depending on the installed PolicyKit rules and desktop session.
- Wi-Fi deactivation can interrupt the current connection.
- The current Bluetooth prototype targets the first detected adapter only; multi-adapter selection is future work.
- A successful D-Bus method return means the request was accepted, not necessarily that hardware has completed the transition. The UI refreshes status after the request.
- These controls remain provisional until tested on a Debian 13 Live session in VirtualBox and then on supported hardware.
