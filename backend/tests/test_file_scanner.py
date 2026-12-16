"""Spec 07 task 9: ClamScanner talks INSTREAM to clamd (faked socket, no network)."""

import struct
from types import SimpleNamespace

import pytest

from apps.files import scanning, storage

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
EXE = b"MZ" + b"\x00" * 64


class FakeSocket:
    def __init__(self, reply: bytes, fail_on_send: bool = False):
        self.reply = reply
        self.fail_on_send = fail_on_send
        self.sent = b""
        self.timeout = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def settimeout(self, t):
        self.timeout = t

    def sendall(self, data):
        if self.fail_on_send:
            raise BrokenPipeError("clamd closed the connection")
        self.sent += data

    def recv(self, n):
        out, self.reply = self.reply[:n], self.reply[n:]
        return out


class Down(scanning.Scanner):
    def scan(self, stored, head):
        return scanning.ScanResult("error", "", "clamd unavailable")


@pytest.fixture
def clamd(monkeypatch, settings):
    settings.CLAMAV_HOST = "clam.test"
    settings.CLAMAV_PORT = 3399
    settings.CLAMAV_TIMEOUT_S = 7
    state = SimpleNamespace(sock=None, addr=None, timeout=None)

    def connect(addr, timeout=None):
        state.addr, state.timeout = addr, timeout
        if isinstance(state.sock, Exception):
            raise state.sock
        return state.sock

    monkeypatch.setattr(scanning.socket, "create_connection", connect)
    monkeypatch.setattr(storage, "local_iter_chunks", lambda key: iter([PNG[:10], PNG[10:]]))
    return state


def stored(name="a.png"):
    return SimpleNamespace(original_name=name, backend="local", key="uploads/k")


def test_clean_file_is_streamed_in_instream_frames(clamd):
    clamd.sock = FakeSocket(b"stream: OK\0")
    r = scanning.ClamScanner().scan(stored(), PNG)
    assert (r.status, r.mime) == ("clean", "image/png")
    assert clamd.addr == ("clam.test", 3399) and clamd.timeout == 7
    sent = clamd.sock.sent
    assert sent.startswith(b"zINSTREAM\0") and sent.endswith(struct.pack(">I", 0))
    assert struct.pack(">I", 10) + PNG[:10] in sent


def test_virus_is_blocked_with_the_signature(clamd):
    clamd.sock = FakeSocket(b"stream: Eicar-Test-Signature FOUND\0")
    r = scanning.ClamScanner().scan(stored(), PNG)
    assert r.status == "blocked" and "Eicar-Test-Signature" in r.detail


@pytest.mark.parametrize(
    "sock",
    [
        ConnectionRefusedError("down"),
        TimeoutError("timed out"),
        FakeSocket(b"", fail_on_send=True),
        FakeSocket(b"INSTREAM size limit exceeded. ERROR\0"),
        FakeSocket(b""),
    ],
)
def test_clamd_down_or_bad_reply_is_an_error(clamd, sock):
    clamd.sock = sock
    assert scanning.ClamScanner().scan(stored(), PNG).status == "error"


def test_magic_mismatch_blocks_without_calling_clamd(clamd):
    clamd.sock = ConnectionRefusedError("must not connect")
    assert scanning.ClamScanner().scan(stored("a.pdf"), PNG).status == "blocked"
    assert scanning.ClamScanner().scan(stored("a.png"), EXE).status == "blocked"
    assert clamd.addr is None


def test_noop_stays_the_default_and_clam_is_selectable(settings):
    assert settings.FILES_SCANNER == "apps.files.scanning.NoopScanner"
    assert type(scanning.get_scanner()) is scanning.NoopScanner
    settings.FILES_SCANNER = "apps.files.scanning.ClamScanner"
    assert type(scanning.get_scanner()) is scanning.ClamScanner
    assert settings.CLAMAV_HOST == "clamav" and settings.CLAMAV_PORT == 3310
    assert settings.CLAMAV_TIMEOUT_S == 10


def test_a_scanner_error_leaves_the_file_pending_and_the_engine_retries(db, settings, tmp_path):
    from apps.engine import runner
    from apps.files.models import ScanStatus, StoredFile
    from tests.factories import UserFactory
    from tests.integration.test_files import upload

    settings.MEDIA_ROOT = str(tmp_path)
    settings.FILES_BACKEND = "local"
    fid, _ = upload(UserFactory())
    StoredFile.objects.filter(uuid=fid).update(scan_status=ScanStatus.PENDING)

    settings.FILES_SCANNER = f"{__name__}.Down"
    run = runner.execute("files.scan", {"file_uuid": fid})
    assert run.status != "succeeded"  # the engine saw a failure and will retry
    assert StoredFile.objects.get(uuid=fid).scan_status == ScanStatus.PENDING
