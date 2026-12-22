from __future__ import annotations

import socket
from dataclasses import dataclass
from typing import Iterable

try:
    import psutil
except ImportError:  # Keep import errors clear when launched without dependencies.
    psutil = None


@dataclass(frozen=True)
class Endpoint:
    pid: int | None
    process: str
    local_address: str
    local_port: int | None
    remote_address: str
    remote_port: int | None
    protocol: str
    state: str


def _address_parts(address) -> tuple[str, int | None]:
    if not address:
        return "", None
    # psutil uses addr objects with ip/port; tuple fallback supports older versions.
    if hasattr(address, "ip"):
        return str(address.ip), int(address.port)
    if isinstance(address, tuple) and len(address) >= 2:
        return str(address[0]), int(address[1])
    return str(address), None


def _process_label(pid: int | None, cache: dict[int, str]) -> str:
    if pid is None:
        return "Unknown process"
    if pid in cache:
        return cache[pid]
    try:
        name = psutil.Process(pid).name() or "Unknown process"
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, OSError):
        name = "Unavailable"
    cache[pid] = name
    return name


def enumerate_endpoints() -> list[Endpoint]:
    """Return real TCP connections and UDP bindings visible to this user."""
    if psutil is None:
        raise RuntimeError("Missing dependency: install requirements.txt first.")

    rows: list[Endpoint] = []
    names: dict[int, str] = {}
    try:
        connections = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, OSError) as exc:
        raise RuntimeError(f"Windows did not allow connection enumeration: {exc}") from exc

    for conn in connections:
        family = conn.family
        sock_type = conn.type
        protocol = "TCP" if sock_type == socket.SOCK_STREAM else "UDP"
        local_ip, local_port = _address_parts(conn.laddr)
        remote_ip, remote_port = _address_parts(conn.raddr)
        pid = conn.pid
        state = conn.status if protocol == "TCP" else "BOUND"
        rows.append(Endpoint(
            pid=pid,
            process=_process_label(pid, names),
            local_address=local_ip or "*",
            local_port=local_port,
            remote_address=remote_ip,
            remote_port=remote_port,
            protocol=protocol,
            state=state or "UNKNOWN",
        ))

    rows.sort(key=lambda item: (
        item.local_port if item.local_port is not None else -1,
        item.protocol,
        item.process.casefold(),
        item.pid if item.pid is not None else -1,
    ))
    return rows


def terminate_process(pid: int, expected_name: str) -> tuple[bool, str]:
    """Terminate only after checking PID still refers to the selected process."""
    if psutil is None:
        return False, "Missing dependency: install requirements.txt first."
    if pid <= 0:
        return False, "Invalid process ID."
    try:
        proc = psutil.Process(pid)
        actual_name = proc.name()
        if actual_name.casefold() != expected_name.casefold():
            return False, "The process changed since it was selected. Refresh and try again."
        if pid in (0, 4):
            return False, "System processes cannot be terminated from PORT PLEASE."
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except psutil.TimeoutExpired:
            return False, "The process did not exit within 3 seconds. It was not force-killed."
        return True, f"{actual_name} (PID {pid}) exited."
    except psutil.NoSuchProcess:
        return False, "That process has already exited. Refresh the list."
    except psutil.AccessDenied:
        return False, "Access denied. PORT PLEASE will not request administrator access."
    except (OSError, psutil.Error) as exc:
        return False, f"Could not terminate process: {exc}"
