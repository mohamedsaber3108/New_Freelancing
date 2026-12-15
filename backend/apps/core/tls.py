"""TLS certificate expiry check (read-only; opens one TCP+TLS connection)."""

from __future__ import annotations

import socket
import ssl
import time

DEFAULT_MIN_DAYS = 14


def days_until_expiry(host: str, port: int = 443, timeout: float = 10.0) -> float:
    """Days until the certificate served by host:port expires (negative if already expired).

    Uses normal certificate verification, so an untrusted, mismatched or already-expired
    certificate raises ssl.SSLError instead of returning a number.
    """
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            cert = tls.getpeercert()
    not_after = ssl.cert_time_to_seconds(cert["notAfter"])
    return (not_after - time.time()) / 86400.0
