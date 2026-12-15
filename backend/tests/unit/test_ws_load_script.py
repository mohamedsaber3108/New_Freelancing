"""The load-test script is not run in CI; its frame codec and safety guard are."""

import asyncio
import importlib.util
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

_PATH = Path(__file__).resolve().parents[3] / "scripts" / "loadtest" / "ws_load.py"
_spec = importlib.util.spec_from_file_location("ws_load", _PATH)
ws_load = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ws_load)


def _unmask(frame: bytes) -> tuple[int, bytes]:
    opcode, length = frame[0] & 0x0F, frame[1] & 0x7F
    pos = 2
    if length == 126:
        length, pos = int.from_bytes(frame[2:4], "big"), 4
    elif length == 127:
        length, pos = int.from_bytes(frame[2:10], "big"), 10
    mask = frame[pos : pos + 4]
    data = frame[pos + 4 : pos + 4 + length]
    return opcode, bytes(b ^ mask[i % 4] for i, b in enumerate(data))


@pytest.mark.parametrize("size", [0, 5, 125, 126, 70000])
def test_client_frames_are_masked_and_round_trip(size):
    text = "é" * (size // 2) + "x" * (size % 2)
    frame = ws_load.encode_frame(text)
    assert frame[1] & 0x80  # clients must mask
    opcode, payload = _unmask(frame)
    assert opcode == 1 and payload.decode() == text


def test_server_frames_are_read_with_extended_lengths():
    async def go():
        for body in (b"", b"hi", b"x" * 300):
            reader = asyncio.StreamReader()
            n = len(body)
            head = bytes([0x81]) + (bytes([n]) if n < 126 else bytes([126]) + n.to_bytes(2, "big"))
            reader.feed_data(head + body)
            assert await ws_load.read_frame(reader) == (1, body)

    asyncio.run(go())


def test_refuses_production_and_unconfirmed_runs():
    base = ["--conversation", "c", "--tokens-file", "t"]
    with pytest.raises(SystemExit):
        ws_load.parse_args(["--base", "https://staging.example.com", *base])  # no confirmation
    with pytest.raises(SystemExit):
        ws_load.parse_args(
            ["--base", "https://freelancing-platform.usamif.com", *base, "--staging-confirmed"]
        )
    ok = ws_load.parse_args(["--base", "https://staging.example.com", *base, "--staging-confirmed"])
    assert ok.sockets == 500 and ok.rate == 50


def test_percentile():
    assert ws_load.percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10
    assert ws_load.percentile([5], 50) == 5
