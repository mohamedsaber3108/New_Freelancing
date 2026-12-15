"""Spec 05 gap closing: gateway `stream` and `embed`, SSE run stream, Langfuse trace content,
AI memory settings, adapters' stream and embed transports (mocked, no network)."""

from __future__ import annotations

import json
import sys
import types
from decimal import Decimal

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.ai import adapters, gateway
from apps.ai.adapters import AdapterError, AdapterRequest, AdapterResponse
from apps.ai.adapters.anthropic_adapter import AnthropicAdapter
from apps.ai.adapters.openai_compatible import OpenAICompatibleAdapter
from apps.ai.models import AIBudgetUsage, AICall, AIEngineConfig, AIJob, AIPricing
from apps.platform.models import AIMemorySettings
from tests.ai_helpers import FakeAdapter, enable
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

API = "/api/v1"


@pytest.fixture(autouse=True)
def _fresh():
    cache.clear()
    yield
    cache.clear()


class StreamAdapter(FakeAdapter):
    """Scripted streaming adapter: `pieces` are yielded, then `end` (an exception or None)."""

    def __init__(self, pieces, end=None, usage=(120, 30, 0)):
        super().__init__([])
        self.pieces, self.end, self.usage = pieces, end, usage
        self.vectors = [[0.1, 0.2], [0.3, 0.4]]
        self.supports_embed = True

    def stream(self, req):
        self.requests.append(req)
        for p in self.pieces:
            yield p
        if self.end is not None:
            raise self.end
        tin, tout, cached = self.usage
        return AdapterResponse(
            data="".join(self.pieces),
            model=req.model,
            tokens_in=tin,
            tokens_out=tout,
            tokens_cached=cached,
        )

    def embed(self, texts, model):
        self.requests.append(texts)
        if isinstance(self.end, Exception):
            raise self.end
        return AdapterResponse(data=self.vectors[: len(texts)], model=model, tokens_in=40)


def _turn_on(engine, adapter, **cfg):
    adapters.register("fake", adapter)
    AIEngineConfig.objects.update_or_create(
        engine=engine,
        defaults={"adapter": "fake", "model": "m-small", "enabled": True, **cfg},
    )
    AIPricing.objects.update_or_create(
        model="m-small",
        defaults={"input_per_mtok": 1, "output_per_mtok": 5, "cached_input_per_mtok": "0.1"},
    )


SPEC = gateway.CallSpec(engine="route.explain", purpose="test.stream")


# ── gateway.stream ────────────────────────────────────────────────────────────
def test_stream_yields_the_pieces_then_logs_cost_and_tokens():
    fake = StreamAdapter(["Hel", "lo ", "there"])
    _turn_on("route.explain", fake)
    s = gateway.stream(SPEC, system="sys", user="hi", baseline="BASE")
    assert list(s) == ["Hel", "lo ", "there"]
    assert (s.ai_status, s.from_ai) == ("ok", True)
    call = AICall.objects.get()
    assert (call.outcome, call.tokens_in, call.tokens_out) == ("ok", 120, 30)
    assert call.cost_usd == Decimal("0.000270")  # 120 in at 1/Mtok + 30 out at 5/Mtok


def test_stream_with_the_engine_off_yields_the_baseline_and_makes_no_call():
    s = gateway.stream(SPEC, system="sys", user="hi", baseline="BASE")
    assert list(s) == ["BASE"] and s.ai_status == "off" and s.from_ai is False
    assert AICall.objects.count() == 0


def test_stream_that_fails_before_the_first_piece_falls_back_to_the_baseline():
    _turn_on("route.explain", StreamAdapter([], end=AdapterError("503")))
    s = gateway.stream(SPEC, system="sys", user="hi", baseline="BASE")
    assert list(s) == ["BASE"] and s.ai_status == "error" and s.from_ai is False
    assert AICall.objects.get().outcome == "error"


def test_stream_that_fails_midway_ends_with_what_was_sent_and_is_logged_as_an_error():
    _turn_on("route.explain", StreamAdapter(["Part one. "], end=AdapterError("reset")))
    s = gateway.stream(SPEC, system="sys", user="hi", baseline="BASE")
    assert list(s) == ["Part one. "]  # the reader keeps the partial text, no baseline appended
    assert s.ai_status == "error" and s.from_ai is True
    assert AICall.objects.get().outcome == "error"


def test_stream_redacts_personal_data_and_respects_the_budget(settings):
    fake = StreamAdapter(["ok"])
    _turn_on("route.explain", fake)
    list(gateway.stream(SPEC, system="sys", user="mail me at sara@example.com", baseline="B"))
    assert "sara@example.com" not in fake.requests[0].user and "[EMAIL]" in fake.requests[0].user
    settings.AI_BUDGETS_USD = {"engine_daily": 0.0}
    s = gateway.stream(SPEC, system="sys", user="again", baseline="BASE")
    assert list(s) == ["BASE"] and s.ai_status == "budget_exceeded"
    assert len(fake.requests) == 1  # the model was not called the second time


def test_a_reader_that_stops_early_still_settles_the_budget():
    _turn_on("route.explain", StreamAdapter(["a", "b", "c"]))
    it = iter(gateway.stream(SPEC, system="sys", user="hi", baseline="B"))
    assert next(it) == "a"
    it.close()
    assert AICall.objects.get().outcome == "cancelled"
    assert all(u.reserved_usd == 0 for u in AIBudgetUsage.objects.all())  # nothing stays reserved


def test_the_default_adapter_stream_sends_the_whole_answer_as_one_piece():
    fake = FakeAdapter(["whole answer"])
    pieces = fake.stream(AdapterRequest("s", "u", None, 10, "m"))
    got = []
    try:
        while True:
            got.append(next(pieces))
    except StopIteration as done:
        final = done.value
    assert got == ["whole answer"] and final.data == "whole answer"


# ── gateway.embed ─────────────────────────────────────────────────────────────
EMB = gateway.CallSpec(engine="search.embed", purpose="test.embed")


def test_embed_returns_vectors_and_logs_the_call():
    fake = StreamAdapter([])
    _turn_on("search.embed", fake)
    res = gateway.embed(EMB, ["one", "two"])
    assert res.ai_status == "ok" and res.data == [[0.1, 0.2], [0.3, 0.4]] and res.from_ai
    call = AICall.objects.get()
    assert call.outcome == "ok" and call.tokens_in == 40 and call.cost_usd == Decimal("0.000040")


def test_embed_redacts_and_falls_back_to_the_baseline():
    fake = StreamAdapter([])
    _turn_on("search.embed", fake)
    gateway.embed(EMB, ["call 01012345678"])
    assert fake.requests[0] == ["call [PHONE]"]
    assert gateway.embed(gateway.CallSpec("brief.extract", "t"), ["x"], baseline="B").data == "B"
    assert gateway.embed(EMB, [], baseline="B").ai_status == "unavailable"
    bad = StreamAdapter([], end=AdapterError("500"))
    _turn_on("search.embed", bad)
    out = gateway.embed(EMB, ["x"], baseline="B")
    assert (out.data, out.ai_status) == ("B", "error")


def test_embed_rejects_a_wrong_number_of_vectors_and_refuses_adapters_without_embeddings():
    wrong = StreamAdapter([])
    wrong.vectors = [[1.0]]
    _turn_on("search.embed", wrong)
    assert gateway.embed(EMB, ["a", "b"], baseline=None).ai_status == "invalid_output"
    enable("search.embed", [])  # the plain FakeAdapter has no embeddings endpoint
    assert gateway.embed(EMB, ["a"]).ai_status == "unavailable"


# ── transports (mocked httpx / SDK) ───────────────────────────────────────────
class _Resp:
    def __init__(self, lines=(), body=None):
        self._lines, self._body = list(lines), body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def raise_for_status(self):
        pass

    def iter_lines(self):
        return iter(self._lines)

    def json(self):
        return self._body


def _sse(*events):
    return [f"data: {json.dumps(e)}" for e in events] + ["data: [DONE]"]


def test_openai_compatible_stream_reads_server_sent_events(monkeypatch, settings):
    import httpx

    settings.AI_API_KEY = "test-key"
    seen = {}

    def fake_stream(method, url, **kw):
        seen.update(url=url, body=kw["json"])
        return _Resp(
            _sse(
                {"choices": [{"delta": {"content": "Hel"}}]},
                {"choices": [{"delta": {"content": "lo"}}]},
                {"choices": [], "usage": {"prompt_tokens": 9, "completion_tokens": 2}},
            )
        )

    monkeypatch.setattr(httpx, "stream", fake_stream)
    pieces = OpenAICompatibleAdapter().stream(AdapterRequest("s", "u", None, 50, "gpt-x"))
    got = []
    try:
        while True:
            got.append(next(pieces))
    except StopIteration as done:
        final = done.value
    assert got == ["Hel", "lo"] and final.data == "Hello"
    assert (final.tokens_in, final.tokens_out) == (9, 2)
    assert seen["url"].endswith("/chat/completions") and seen["body"]["stream"] is True


def test_openai_compatible_stream_maps_a_failure_to_adapter_error(monkeypatch):
    import httpx

    def boom(*a, **k):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx, "stream", boom)
    with pytest.raises(AdapterError):
        list(OpenAICompatibleAdapter().stream(AdapterRequest("s", "u", None, 5, "m")))


def test_openai_compatible_embed_sorts_by_index_and_reads_usage(monkeypatch, settings):
    import httpx

    settings.AI_API_KEY = "test-key"
    body = {
        "data": [
            {"index": 1, "embedding": [0.3, 0.4]},
            {"index": 0, "embedding": [0.1, 0.2]},
        ],
        "usage": {"prompt_tokens": 7},
    }
    monkeypatch.setattr(httpx, "post", lambda url, **kw: _Resp(body=body))
    resp = OpenAICompatibleAdapter().embed(["a", "b"], "emb-model")
    assert resp.data == [[0.1, 0.2], [0.3, 0.4]] and resp.tokens_in == 7
    monkeypatch.setattr(httpx, "post", lambda *a, **k: (_ for _ in ()).throw(ValueError("x")))
    with pytest.raises(AdapterError):
        OpenAICompatibleAdapter().embed(["a"], "emb-model")


def test_anthropic_stream_uses_the_sdk_text_stream_and_final_usage():
    usage = types.SimpleNamespace(
        input_tokens=10, output_tokens=4, cache_read_input_tokens=6, cache_creation_input_tokens=0
    )

    class _Stream:
        text_stream = iter(["Hi ", "there"])

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get_final_message(self):
            return types.SimpleNamespace(usage=usage)

    client = types.SimpleNamespace(messages=types.SimpleNamespace(stream=lambda **kw: _Stream()))
    pieces = AnthropicAdapter(client=client).stream(AdapterRequest("s", "u", None, 50, "claude-x"))
    got = []
    try:
        while True:
            got.append(next(pieces))
    except StopIteration as done:
        final = done.value
    assert got == ["Hi ", "there"] and final.data == "Hi there"
    assert (final.tokens_in, final.tokens_out, final.tokens_cached) == (16, 4, 6)
    assert AnthropicAdapter().supports_embed is False
    with pytest.raises(AdapterError):
        AnthropicAdapter().embed(["x"], "m")


# ── SSE stream of a run ───────────────────────────────────────────────────────
def _client(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _events(resp):
    from asgiref.sync import async_to_sync

    async def collect():
        return b"".join([chunk async for chunk in resp.streaming_content])

    body = (
        async_to_sync(collect)() if resp.is_async else b"".join(resp.streaming_content)
    ).decode()
    return [
        (blk.split("\n")[0][7:], json.loads(blk.split("\n")[1][6:]))
        for blk in body.split("\n\n")
        if blk.startswith("event:")
    ]


def _job(user, **kw):
    return AIJob.objects.create(
        engine="route.explain",
        actor=user,
        baseline={"summary": "base"},
        **kw,
    )


def test_run_stream_sends_the_finished_run_and_ends(recwarn):
    user = UserFactory()
    job = _job(user, status="done", ai_status="ok", result={"summary": "refined"})
    resp = _client(user).get(f"{API}/ai/runs/{job.uuid}/stream")
    assert resp.status_code == 200 and resp["Content-Type"].startswith("text/event-stream")
    assert resp["Cache-Control"] == "no-cache"
    events = _events(resp)
    assert [e for e, _ in events] == ["run", "end"]
    run = events[0][1]
    assert run["status"] == "done" and run["refined"] == {"summary": "refined"}
    assert run["disclosure"] is True and run["baseline"] == {"summary": "base"}


def test_run_stream_of_a_queued_run_times_out_so_the_client_can_poll(monkeypatch):
    from apps.ai import views

    monkeypatch.setattr(views, "STREAM_MAX_SECONDS", 0)
    monkeypatch.setattr(views, "STREAM_POLL_SECONDS", 0)
    user = UserFactory()
    job = _job(user)  # queued
    events = _events(_client(user).get(f"{API}/ai/runs/{job.uuid}/stream"))
    assert [e for e, _ in events] == ["run", "timeout"] and events[0][1]["status"] == "queued"


def test_run_stream_is_private_to_the_user_who_started_the_run():
    owner = UserFactory()
    job = _job(owner, status="done", ai_status="ok", result={})
    assert _client(UserFactory()).get(f"{API}/ai/runs/{job.uuid}/stream").status_code == 404
    assert APIClient().get(f"{API}/ai/runs/{job.uuid}/stream").status_code in (401, 403)


# ── Langfuse trace keeps raw text out ─────────────────────────────────────────
def test_langfuse_receives_metadata_only_never_the_text_or_the_answer(settings):
    settings.LANGFUSE_ENABLED = True
    sent = []

    class FakeLangfuse:
        def trace(self, **kw):
            sent.append(kw)

    fake_module = types.ModuleType("langfuse")
    fake_module.Langfuse = FakeLangfuse
    sys.modules["langfuse"] = fake_module
    try:
        enable("route.explain", [{"routes": [], "summary": "SECRET-ANSWER"}])
        from apps.ai.dalel.explain import ROUTE

        res = gateway.structured(
            gateway.CallSpec(engine="route.explain", purpose="trace.test"),
            system="sys",
            user="my phone is 01012345678 and mail sara@example.com",
            schema=ROUTE.schema,
            baseline={"routes": [], "summary": "base"},
        )
    finally:
        sys.modules.pop("langfuse", None)
    assert res.ai_status == "ok" and len(sent) == 1
    trace = sent[0]
    assert set(trace["metadata"]) == {
        "purpose",
        "model",
        "prompt_version",
        "outcome",
        "tokens_in",
        "tokens_out",
        "tokens_cached",
        "cost_usd",
        "latency_ms",
    }
    dumped = json.dumps(trace, default=str)
    for raw in ("01012345678", "sara@example.com", "SECRET-ANSWER", "sys"):
        assert raw not in dumped
    assert trace["id"] == AICall.objects.get().trace_id  # joins the local AICall row


def test_a_failing_langfuse_never_breaks_the_call(settings):
    settings.LANGFUSE_ENABLED = True

    class Broken:
        def trace(self, **kw):
            raise RuntimeError("langfuse down")

    mod = types.ModuleType("langfuse")
    mod.Langfuse = Broken
    sys.modules["langfuse"] = mod
    try:
        enable("route.explain", [{"routes": [], "summary": "s"}])
        from apps.ai.dalel.explain import ROUTE

        res = gateway.structured(
            SPEC, system="s", user="u", schema=ROUTE.schema, baseline={"routes": [], "summary": ""}
        )
    finally:
        sys.modules.pop("langfuse", None)
    assert res.ai_status == "ok" and AICall.objects.count() == 1


# ── AI memory settings (requirement 4.2) ──────────────────────────────────────
@pytest.mark.parametrize("enabled", [False, True])
def test_a_gateway_call_never_writes_to_the_users_ai_memory(enabled):
    from apps.ai.dalel.explain import ROUTE

    user = UserFactory()
    AIMemorySettings.objects.create(user=user, enabled=enabled, recent_memories=[{"id": "m1"}])
    enable("route.explain", [{"routes": [], "summary": "s"}])
    res = gateway.structured(
        gateway.CallSpec(engine="route.explain", purpose="mem.test", actor=user),
        system="s",
        user="remember that I like React",
        schema=ROUTE.schema,
        baseline={"routes": [], "summary": ""},
    )
    assert res.ai_status == "ok"
    mem = AIMemorySettings.objects.get(user=user)
    assert mem.recent_memories == [{"id": "m1"}] and mem.enabled is enabled


def test_forget_deletes_the_stored_memory_and_keeps_the_others():
    user = UserFactory()
    AIMemorySettings.objects.create(
        user=user, enabled=False, recent_memories=[{"id": "m1"}, {"id": "m2"}]
    )
    resp = _client(user).post(f"{API}/platform/memory-forget", {"id": "m1"}, format="json")
    assert resp.status_code == 200
    assert resp.json()["data"]["recentMemories"] == [{"id": "m2"}]
    assert AIMemorySettings.objects.get(user=user).recent_memories == [{"id": "m2"}]
