#!/usr/bin/env python3
"""
ddd_remote.py – Remote control client for DomesdayDuplicator.

The DomesdayDuplicator GUI application listens on localhost:52520 for simple
text commands.  This script lets you start, stop, or query a capture session
from any other Python script (or from the command line).

Command-line usage
------------------
    python ddd_remote.py start   # begin capturing
    python ddd_remote.py stop    # stop capturing
    python ddd_remote.py status  # print "STATUS: running" or "STATUS: stopped"

Scripted usage
--------------
    from ddd_remote import DddRemote

    remote = DddRemote()          # host/port can be overridden in __init__
    remote.start()
    time.sleep(60)
    remote.stop()
    print(remote.status())        # "running" or "stopped"

Exit codes
----------
    0 – command accepted (OK or STATUS response)
    1 – command rejected (ERROR response) or connection failure
"""

import socket
import sys

# ──────────────────────────────────────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────────────────────────────────────

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 52520
TIMEOUT_SECONDS = 5.0


class DddRemote:
    """Thin wrapper around the DomesdayDuplicator remote-control socket."""

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT):
        self.host = host
        self.port = port

    # ── raw send/receive ──────────────────────────────────────────────────────

    def send_command(self, command: str) -> str:
        """Send *command* and return the single-line response (stripped).

        Raises ``ConnectionRefusedError`` if the app is not running, or
        ``TimeoutError`` if it does not reply within ``TIMEOUT_SECONDS``.
        """
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(TIMEOUT_SECONDS)
            sock.connect((self.host, self.port))
            sock.sendall((command.strip().upper() + "\n").encode())
            response = sock.recv(1024).decode().strip()
        return response

    # ── high-level helpers ────────────────────────────────────────────────────

    def start(self) -> str:
        """Start a capture session.  Returns "OK" or raises on error."""
        resp = self.send_command("START")
        if resp.startswith("ERROR"):
            raise RuntimeError(resp)
        return resp

    def stop(self) -> str:
        """Stop the current capture session.  Returns "OK" or raises on error."""
        resp = self.send_command("STOP")
        if resp.startswith("ERROR"):
            raise RuntimeError(resp)
        return resp

    def status(self) -> str:
        """Return "running" or "stopped"."""
        resp = self.send_command("STATUS")
        # Response format: "STATUS: running" or "STATUS: stopped"
        return resp.split(":", 1)[-1].strip().lower()


# ──────────────────────────────────────────────────────────────────────────────
# Command-line entry point
# ──────────────────────────────────────────────────────────────────────────────

def _usage():
    print("Usage: ddd_remote.py <start|stop|status>", file=sys.stderr)
    sys.exit(1)


def main():
    if len(sys.argv) < 2:
        _usage()

    cmd = sys.argv[1].lower()
    if cmd not in ("start", "stop", "status"):
        _usage()

    remote = DddRemote()
    try:
        response = remote.send_command(cmd)
        print(response)
        sys.exit(1 if response.startswith("ERROR") else 0)
    except ConnectionRefusedError:
        print(
            "ERROR: Could not connect to DomesdayDuplicator on "
            f"{DEFAULT_HOST}:{DEFAULT_PORT}. Is the application running?",
            file=sys.stderr,
        )
        sys.exit(1)
    except TimeoutError:
        print("ERROR: Connection timed out.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
