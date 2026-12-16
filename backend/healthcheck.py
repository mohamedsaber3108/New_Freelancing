"""Container liveness probe (Dockerfile HEALTHCHECK). Exit 0 = healthy.

Only the web role serves HTTP. The worker and beat roles share this image, so for them
(PID 1 is not gunicorn) the probe passes without an HTTP call.
"""

import os
import sys
import urllib.request


def _pid1_is_gunicorn() -> bool:
    try:
        with open("/proc/1/cmdline", "rb") as fh:
            return b"gunicorn" in fh.read()
    except OSError:
        return True  # cannot tell: probe the HTTP port


def main() -> int:
    if not _pid1_is_gunicorn():
        return 0
    host = os.environ.get("ALLOWED_HOSTS", "localhost").split(",")[0].strip().lstrip(".")
    if host in ("", "*"):
        host = "localhost"
    # X-Forwarded-Proto keeps SECURE_SSL_REDIRECT from turning the probe into a 301.
    req = urllib.request.Request(
        "http://127.0.0.1:8000/health/live/",
        headers={"Host": host, "X-Forwarded-Proto": "https"},
    )
    try:
        return 0 if urllib.request.urlopen(req, timeout=4).status == 200 else 1  # nosec B310
    except Exception:
        return 1


if __name__ == "__main__":
    sys.exit(main())
