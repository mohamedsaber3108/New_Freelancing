"""Spec 05: gateway, budget, cache, redaction, prompts, adapters. No network, no real key."""

from __future__ import annotations

import json
import sys
import types
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.test import override_settings

from apps.ai import adapters, budget, cache, gateway, prompt_loader, routing
from apps.ai.adapters import AdapterError, AdapterRequest
from apps.ai.adapters.anthropic_adapter import AnthropicAdapter
from apps.ai.models import AIBudgetUsage, AICall, AIEngineConfig, AIPricing
from apps.ai.redact import redact, redact_obj
from apps.ai.schema import (
    Bool,
    Enum,
    Int,
    List,
    Num,
    Obj,
    SchemaError,
    Str,
    to_json_schema,
    validate,
)
from tests.ai_helpers import FakeAdapter
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

SCHEMA = Obj({"answer": Str(max_len=50), "score": Num(minimum=0, maximum=1)})
BASELINE = {"answer": "baseline", "score": 0.0}


@pytest.fixture(autouse=True)
def _fresh_cache():
    from django.core.cache import cache as django_cache

    django_cache.clear()


@pytest.fixture
def live():
    """Switch engine `moderation.screen` on with the fake adapter and a price."""

    def make(script, **cfg):
        fake = FakeAdapter(script, tokens=cfg.pop("tokens", (100, 20, 0)))
        adapters.register("fake", fake)
        AIEngineConfig.objects.update_or_create(
            engine="moderation.screen",
            defaults={
                "adapter": "fake",
                "model": "m-small",
                "enabled": True,
                "cache_ttl_s": cfg.pop("cache_ttl_s", 3600),
                **cfg,
            },
        )
        AIPricing.objects.update_or_create(
            model="m-small",
            defaults={"input_per_mtok": 1, "output_per_mtok": 5, "cached_input_per_mtok": "0.1"},
        )
        return fake

    yield make
    adapters.register("fake", FakeAdapter([]))


def _spec(user=None, **kw):
    return gateway.CallSpec(engine="moderation.screen", purpose="test", actor=user, **kw)


def _call(user=None, text="hello", **kw):
    return gateway.structured(
        _spec(user), system="SYSTEM", user=text, schema=SCHEMA, baseline=BASELINE, **kw
    )


# ── schema ─────────────────────────────────────────────────────────────────────
def test_schema_validates_and_drops_unknown_keys():
    out = validate(SCHEMA, {"answer": " ok ", "score": 1, "extra": "x"})
    assert out == {"answer": "ok", "score": 1}


@pytest.mark.parametrize(
    "bad",
    [
        {"score": 0.5},
        {"answer": 5, "score": 0.5},
        {"answer": "x" * 51, "score": 0.5},
        {"answer": "a", "score": 2},
        {"answer": "a", "score": True},
        "text",
        None,
    ],
)
def test_schema_rejects_bad_answers(bad):
    with pytest.raises(SchemaError):
        validate(SCHEMA, bad)


def test_schema_enum_list_int_and_json_schema():
    s = Obj({"k": Enum("a", "b"), "n": Int(minimum=1), "xs": List(Str(), max_items=2)})
    assert validate(s, {"k": "a", "n": 2.0, "xs": ["p"]})["n"] == 2
    for bad in (
        {"k": "c", "n": 1, "xs": []},
        {"k": "a", "n": 1.5, "xs": []},
        {"k": "a", "n": 1, "xs": ["1", "2", "3"]},
    ):
        with pytest.raises(SchemaError):
            validate(s, bad)
    js = to_json_schema(s)
    assert js["required"] == ["k", "n", "xs"] and js["additionalProperties"] is False


def test_engine_schemas_are_pydantic_v2_models_with_a_plain_provider_schema():
    import importlib
    import pkgutil

    from pydantic import BaseModel

    import apps.ai.dalel as pkg
    from apps.ai.dalel.base import ENGINES

    for m in pkgutil.iter_modules(pkg.__path__):
        importlib.import_module(f"apps.ai.dalel.{m.name}")
    assert len(ENGINES) >= 10
    allowed = {"type", "properties", "required", "items", "enum", "anyOf", "additionalProperties"}

    for name, engine in ENGINES.items():
        assert issubclass(engine.schema, BaseModel), name
        stack = [to_json_schema(engine.schema)]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                assert set(node) - {"properties"} <= allowed, (name, set(node))
                stack.extend(node.get("properties", {}).values())
                for key in ("items", "additionalProperties"):
                    if isinstance(node.get(key), dict):
                        stack.append(node[key])
                stack.extend(node.get("anyOf", []))


def test_schema_nullable_nested_optional_and_key_names_that_shadow_model_attributes():
    s = Obj(
        {
            "schema": Str(),  # would shadow BaseModel.schema without the alias
            "json": Int(nullable=True),
            "inner": Obj({"flag": Bool()}),
            "maybe": Str(required=False),
        }
    )
    ok = validate(s, {"schema": " a ", "json": None, "inner": {"flag": True, "z": 1}})
    assert ok == {"schema": "a", "json": None, "inner": {"flag": True}}  # unset optional is omitted
    for bad in (
        {"schema": "a", "json": 1, "inner": {"flag": 1}},  # 1 is not a boolean
        {"schema": None, "json": 1, "inner": {"flag": True}},  # null in a non-null slot
        {"schema": "a", "json": True, "inner": {"flag": True}},  # a boolean is not an int
        {"schema": "a", "json": 1, "inner": "x"},
        {"schema": "a", "json": 1},  # missing required
        "not an object",
    ):
        with pytest.raises(SchemaError):
            validate(s, bad)
    js = to_json_schema(s)
    assert js["properties"]["json"] == {"anyOf": [{"type": "integer"}, {"type": "null"}]}
    assert js["required"] == ["schema", "json", "inner"]


# ── redaction ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "text,tag",
    [
        ("call 01012345678 now", "PHONE"),
        ("call +20 101 234 5678 now", "PHONE"),
        ("اتصل على ٠١٢٢٣٣٤٤٥٥٦ دلوقتي", "PHONE"),
        ("whatsapp 0020 100 123 4567", "PHONE"),
        ("reach me +44 7700 900123", "PHONE"),
        ("mail a.b+c@example.co.uk please", "EMAIL"),
        ("id 29801011234567 ok", "NATIONAL_ID"),
        ("رقمي القومي ٢٩٨٠١٠١١٢٣٤٥٦٧", "NATIONAL_ID"),
        ("iban EG380019000500000000263180002", "IBAN"),
        ("iban EG38 0019 0005 0000 0000 2631 8000 2", "IBAN"),
        ("card 4111 1111 1111 1111", "CARD"),
        ("card 4111-1111-1111-1111", "CARD"),
    ],
)
def test_redact_removes_each_kind(text, tag):
    out, counts = redact(text)
    assert f"[{tag}]" in out and counts[tag] == 1 and len(counts) == 1


def test_redact_leaves_ordinary_numbers_and_text():
    text = "Budget 20000 EGP, 3 revisions, 2026-12-20, order 1234567"
    assert redact(text) == (text, {})


def test_redact_card_needs_luhn():
    out, counts = redact("number 4111 1111 1111 1112 here")  # fails the Luhn check
    assert "CARD" not in counts and "1112" in out


def test_redact_obj_walks_nested_structures():
    clean, hits = redact_obj({"a": ["x@y.com", {"b": "01012345678"}], "n": 5})
    assert clean == {"a": ["[EMAIL]", {"b": "[PHONE]"}], "n": 5} and hits == 2


# ── prompts ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("engine", routing.ENGINE_NAMES)
def test_every_engine_has_a_v1_prompt_with_shared_rules(engine):
    text = prompt_loader.load(engine, "v1")
    assert text.startswith("You are Dalel")
    assert "Output schema" in text or "schema" in text
    assert "Eval notes" not in text  # eval notes are for people, not for the model
    assert "202" not in text  # stable prefix: no dates (prompt caching)


def test_prompt_loader_rejects_traversal_and_unknown_versions():
    for engine, version in [
        ("../x", "v1"),
        ("brief.extract", "../v1"),
        ("brief.extract", "v99"),
        ("nope.engine", "v1"),
    ]:
        with pytest.raises(prompt_loader.PromptNotFound):
            prompt_loader.load(engine, version)
    assert prompt_loader.versions("brief.extract") == ["v1"]


# ── cache ──────────────────────────────────────────────────────────────────────
def test_cache_key_depends_on_every_part_and_ignores_whitespace():
    n = cache.normalise
    base = cache.key("e", "v1", "m", n({"t": "a  b"}))
    assert base == cache.key("e", "v1", "m", n({"t": "a b"}))
    assert base != cache.key("e", "v2", "m", n({"t": "a b"}))
    assert base != cache.key("e", "v1", "m2", n({"t": "a b"}))
    assert base != cache.key("e2", "v1", "m", n({"t": "a b"}))
    assert base != cache.key("e", "v1", "m", n({"t": "a c"}))


def test_cache_outage_is_a_miss_not_an_error(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("redis down")

    monkeypatch.setattr(cache.cache, "get", boom)
    monkeypatch.setattr(cache.cache, "set", boom)
    assert cache.get("k") is None
    cache.set("k", {"a": 1}, 60)  # must not raise


# ── budget and pricing ─────────────────────────────────────────────────────────
def test_cost_uses_price_row_cached_rate_and_batch_discount():
    AIPricing.objects.create(
        model="m",
        input_per_mtok=3,
        output_per_mtok=15,
        cached_input_per_mtok="0.3",
        batch_discount="0.5",
    )
    assert budget.cost_usd("m", 1_000_000, 1_000_000) == Decimal("18.000000")
    assert budget.cost_usd("m", 1_000_000, 0, tokens_cached=1_000_000) == Decimal("0.300000")
    assert budget.cost_usd("m", 1_000_000, 1_000_000, batch=True) == Decimal("9.000000")
    with pytest.raises(budget.NoPricing):
        budget.cost_usd("unpriced", 1, 1)


def test_reserve_commit_release_and_limit():
    user = UserFactory()
    scopes = budget.scopes(user, "", "moderation.screen")
    assert {s for s, _p, _l in scopes} == {f"user:{user.pk}", "global", "engine:moderation.screen"}
    with override_settings(AI_BUDGETS_USD={"user_daily": 1.0}):
        scopes = budget.scopes(user, "", "moderation.screen")
        res = budget.reserve(scopes, Decimal("0.6"))
        assert res is not None
        assert budget.reserve(scopes, Decimal("0.6")) is None  # 0.6 reserved + 0.6 > 1.0
        budget.commit(res, Decimal("0.25"))
        row = AIBudgetUsage.objects.get(scope=f"user:{user.pk}")
        assert (row.spent_usd, row.reserved_usd) == (Decimal("0.25"), Decimal("0"))
        res2 = budget.reserve(scopes, Decimal("0.7"))  # 0.25 spent + 0.7 <= 1.0
        assert res2 is not None
        budget.release(res2)
        assert AIBudgetUsage.objects.get(scope=f"user:{user.pk}").reserved_usd == 0
        assert budget.reserve(scopes, Decimal("0.8")) is None  # 0.25 + 0.8 > 1.0


def test_failed_reserve_changes_no_scope():
    user = UserFactory()
    with override_settings(AI_BUDGETS_USD={"user_daily": 0.1, "global_monthly": 100.0}):
        scopes = budget.scopes(user, "org-1", "moderation.screen")
        assert budget.reserve(scopes, Decimal("0.5")) is None
    assert not AIBudgetUsage.objects.filter(reserved_usd__gt=0).exists()


def test_org_scope_is_monthly():
    scopes = budget.scopes(None, "org-9", "e")
    org = next(s for s in scopes if s[0] == "org:org-9")
    assert len(org[1]) == 7  # YYYY-MM


# ── gateway ────────────────────────────────────────────────────────────────────
def test_default_config_is_off_and_never_calls_or_logs():
    fake = FakeAdapter([])
    adapters.register("fake", fake)
    r = _call()
    assert (r.data, r.ai_status, r.from_ai) == (BASELINE, "off", False)
    assert fake.requests == [] and AICall.objects.count() == 0


def test_seeded_rows_are_deterministic_and_disabled():
    rows = {c.engine: c for c in AIEngineConfig.objects.all()}
    assert set(rows) == set(routing.ENGINE_NAMES)
    assert all(c.adapter == "deterministic" and not c.enabled for c in rows.values())
    assert not any(routing.is_live(c) for c in rows.values())


def test_deterministic_adapter_enabled_still_means_off():
    AIEngineConfig.objects.filter(engine="moderation.screen").update(enabled=True)
    assert _call().ai_status == "off"


def test_ok_path_logs_call_charges_budget_and_caches(live):
    user = UserFactory()
    fake = live([{"answer": "from model", "score": 0.5}], tokens=(1000, 200, 0))
    r = _call(user, text="same input")
    assert (r.data, r.ai_status, r.from_ai) == ({"answer": "from model", "score": 0.5}, "ok", True)
    call = AICall.objects.get()
    assert (call.outcome, call.model, call.tokens_in, call.tokens_out) == (
        "ok",
        "m-small",
        1000,
        200,
    )
    assert call.cost_usd == Decimal("0.002000")  # 1000*1/1M + 200*5/1M
    assert call.actor == user and call.prompt_version == "v1" and call.trace_id
    spent = AIBudgetUsage.objects.get(scope=f"user:{user.pk}")
    assert (spent.spent_usd, spent.reserved_usd) == (Decimal("0.002"), Decimal("0"))
    # Second identical call: cache hit, no adapter call, cost 0.
    r2 = _call(user, text="same input")
    assert r2.ai_status == "cache" and r2.data == r.data
    assert len(fake.requests) == 1
    hit = AICall.objects.get(cache_hit=True)
    assert hit.cost_usd == 0 and hit.outcome == "cache"
    assert AIBudgetUsage.objects.get(scope=f"user:{user.pk}").spent_usd == Decimal("0.002")


def test_system_prompt_goes_first_and_schema_is_sent(live):
    fake = live([{"answer": "a", "score": 0}])
    _call(text="USER PART")
    req = fake.requests[0]
    assert req.system == "SYSTEM" and req.user == "USER PART"
    assert req.schema["required"] == ["answer", "score"] and req.baseline == BASELINE


def test_personal_data_is_redacted_before_the_adapter(live):
    fake = live([{"answer": "a", "score": 0}])
    _call(text="mail me a@b.com or 01012345678")
    assert fake.requests[0].user == "mail me [EMAIL] or [PHONE]"


def test_allow_pii_sends_text_unchanged(live):
    fake = live([{"answer": "a", "score": 0}])
    gateway.structured(
        _spec(allow_pii=True), system="S", user="a@b.com", schema=SCHEMA, baseline=BASELINE
    )
    assert fake.requests[0].user == "a@b.com"


def test_invalid_output_is_retried_once_then_baseline(live):
    fake = live([{"answer": "x"}, {"nope": 1}])
    r = _call()
    assert (r.data, r.ai_status) == (BASELINE, "invalid_output")
    assert len(fake.requests) == 2
    call = AICall.objects.get()
    assert call.outcome == "invalid_output" and call.tokens_in == 200  # both attempts counted


def test_invalid_then_valid_succeeds_on_retry(live):
    live([{"bad": 1}, {"answer": "fixed", "score": 1}])
    r = _call()
    assert r.ai_status == "ok" and r.data["answer"] == "fixed"


def test_check_rejects_a_well_formed_but_bad_answer(live):
    live([{"answer": "bad", "score": 1}, {"answer": "bad", "score": 1}])

    def check(ans):
        raise ValueError("no")

    r = _call(check=check)
    assert r.ai_status == "invalid_output" and r.data == BASELINE


def test_transport_error_falls_back_to_fallback_model_then_baseline(live):
    fake = live(
        [AdapterError("503"), {"answer": "second model", "score": 0.2}], fallback_model="m-big"
    )
    AIPricing.objects.create(model="m-big", input_per_mtok=10, output_per_mtok=50)
    r = _call()
    assert r.ai_status == "ok" and r.data["answer"] == "second model"
    assert [q.model for q in fake.requests] == ["m-small", "m-big"]
    assert AICall.objects.get().model == "m-big"


def test_all_models_failing_returns_baseline_and_logs_error(live):
    live([AdapterError("down")])
    r = _call()
    assert (r.data, r.ai_status) == (BASELINE, "error")
    assert AICall.objects.get().outcome == "error"


def test_budget_exceeded_returns_baseline_without_calling_model(live):
    fake = live([{"answer": "never", "score": 0}])
    user = UserFactory()
    with override_settings(AI_BUDGETS_USD={"user_daily": 0.0000001}):
        r = _call(user)
    assert (r.data, r.ai_status) == (BASELINE, "budget_exceeded")
    assert fake.requests == []
    assert AICall.objects.get().outcome == "budget_exceeded"


def test_model_without_a_price_is_never_called(live):
    fake = live([{"answer": "never", "score": 0}])
    AIPricing.objects.all().delete()
    r = _call()
    assert r.ai_status == "no_pricing" and fake.requests == []


def test_adapter_without_a_key_is_unavailable(live):
    live([])
    adapters.register("fake", FakeAdapter([], is_available=False))
    assert _call().ai_status == "unavailable"


def test_confident_baseline_skips_the_model(live):
    fake = live([{"answer": "never", "score": 0}])
    r = _call(confident=True)
    assert (r.data, r.ai_status) == (BASELINE, "confident") and fake.requests == []
    assert AICall.objects.get().outcome == "confident"


def test_a_crash_inside_the_gateway_returns_the_baseline(live, monkeypatch):
    live([{"answer": "a", "score": 0}])
    monkeypatch.setattr(gateway.cache, "get", lambda k: 1 / 0)
    r = _call()
    assert (r.data, r.ai_status) == (BASELINE, "error")


def test_reservation_is_released_when_the_call_fails(live):
    live([AdapterError("x")])
    user = UserFactory()
    _call(user)
    row = AIBudgetUsage.objects.get(scope=f"user:{user.pk}")
    assert row.reserved_usd == 0 and row.spent_usd == 0


def test_complete_returns_text_or_baseline(live):
    live(["Refined text", "", ""])
    ok = gateway.complete(_spec(), system="S", user="u", baseline="base")
    assert (ok.data, ok.ai_status) == ("Refined text", "ok")
    bad = gateway.complete(_spec(), system="S", user="other", baseline="base")
    assert (bad.data, bad.ai_status) == ("base", "invalid_output")


def test_langfuse_flag_without_package_does_not_break_calls(live, settings):
    settings.LANGFUSE_ENABLED = True
    live([{"answer": "a", "score": 0}])
    assert _call().ai_status == "ok"


# ── adapters ───────────────────────────────────────────────────────────────────
def _httpx(response_json=None, raise_exc=None, seen=None):
    mod = types.ModuleType("httpx")

    class _Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return response_json

    def post(url, **kw):
        if seen is not None:
            seen.update(url=url, **kw)
        if raise_exc:
            raise raise_exc
        return _Resp()

    mod.post = post
    return mod


@override_settings(AI_API_KEY="sk-test", AI_BASE_URL="https://llm.invalid/v1")
def test_openai_compatible_parses_json_and_usage(monkeypatch):
    seen = {}
    body = {
        "choices": [{"message": {"content": json.dumps({"answer": "a", "score": 1})}}],
        "usage": {
            "prompt_tokens": 50,
            "completion_tokens": 9,
            "prompt_tokens_details": {"cached_tokens": 20},
        },
    }
    monkeypatch.setitem(sys.modules, "httpx", _httpx(body, seen=seen))
    a = adapters.get("openai_compatible")
    assert a.available()
    r = a.call(AdapterRequest("SYS", "USER", {"type": "object"}, 100, "gpt-x"))
    assert r.data == {"answer": "a", "score": 1}
    assert (r.tokens_in, r.tokens_out, r.tokens_cached) == (50, 9, 20)
    assert seen["url"] == "https://llm.invalid/v1/chat/completions"
    assert seen["json"]["response_format"] == {"type": "json_object"}
    assert "JSON schema" in seen["json"]["messages"][0]["content"]


@override_settings(AI_API_KEY="sk-test")
def test_openai_compatible_maps_failures_to_adapter_error(monkeypatch):
    a = adapters.get("openai_compatible")
    monkeypatch.setitem(sys.modules, "httpx", _httpx(raise_exc=RuntimeError("timeout")))
    with pytest.raises(AdapterError):
        a.call(AdapterRequest("S", "U", None, 10, "m"))
    notjson = {"choices": [{"message": {"content": "not json"}}]}
    monkeypatch.setitem(sys.modules, "httpx", _httpx(notjson))
    with pytest.raises(AdapterError):
        a.call(AdapterRequest("S", "U", {"type": "object"}, 10, "m"))


def test_openai_compatible_unavailable_without_key():
    assert not adapters.get("openai_compatible").available()
    assert adapters.get("anthropic").available() is False  # no key in settings
    assert adapters.get("does-not-exist").name == "deterministic"


class _Block(SimpleNamespace):
    type = "text"


def _message(text, tin=30, tout=7, cached=12, created=0):
    usage = SimpleNamespace(
        input_tokens=tin,
        output_tokens=tout,
        cache_read_input_tokens=cached,
        cache_creation_input_tokens=created,
    )
    return SimpleNamespace(content=[_Block(text=text)], usage=usage, model="claude-test")


class FakeAnthropic:
    def __init__(self, message=None, error=None):
        self.calls, self.message, self.error = [], message, error
        self.messages = SimpleNamespace(
            create=self._create,
            batches=SimpleNamespace(
                create=self._batch_create, retrieve=self._retrieve, results=self._results
            ),
        )
        self.status = "ended"

    def _create(self, **kw):
        self.calls.append(kw)
        if self.error:
            raise self.error
        return self.message

    def _batch_create(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(id="batch_1")

    def _retrieve(self, batch_id):
        return SimpleNamespace(processing_status=self.status)

    def _results(self, batch_id):
        ok = SimpleNamespace(type="succeeded", message=_message('{"answer": "b", "score": 0}'))
        bad = SimpleNamespace(type="errored")
        return [
            SimpleNamespace(custom_id="a", result=ok),
            SimpleNamespace(custom_id="b", result=bad),
        ]


def test_anthropic_sends_cached_system_block_and_json_schema_and_reads_usage():
    client = FakeAnthropic(_message('{"answer": "a", "score": 1}'))
    a = AnthropicAdapter(client=client)
    r = a.call(AdapterRequest("SYSTEM TEXT", "USER", {"type": "object"}, 300, "claude-test"))
    sent = client.calls[0]
    assert sent["system"] == [
        {"type": "text", "text": "SYSTEM TEXT", "cache_control": {"type": "ephemeral"}}
    ]
    assert sent["messages"] == [{"role": "user", "content": "USER"}]
    assert sent["output_config"] == {
        "format": {"type": "json_schema", "schema": {"type": "object"}}
    }
    assert (sent["model"], sent["max_tokens"]) == ("claude-test", 300)
    assert r.data == {"answer": "a", "score": 1}
    assert (r.tokens_in, r.tokens_out, r.tokens_cached) == (42, 7, 12)  # input + cache reads


def test_anthropic_text_mode_and_errors():
    client = FakeAnthropic(_message("plain text"))
    a = AnthropicAdapter(client=client)
    assert a.call(AdapterRequest("S", "U", None, 10, "m")).data == "plain text"
    assert "output_config" not in client.calls[0]
    with pytest.raises(AdapterError):
        AnthropicAdapter(client=FakeAnthropic(error=RuntimeError("429"))).call(
            AdapterRequest("S", "U", None, 10, "m")
        )
    with pytest.raises(AdapterError):  # answer is not JSON although a schema was asked for
        AnthropicAdapter(client=FakeAnthropic(_message("oops"))).call(
            AdapterRequest("S", "U", {"type": "object"}, 10, "m")
        )


def test_anthropic_batches_submit_and_fetch():
    client = FakeAnthropic()
    a = AnthropicAdapter(client=client)
    req = AdapterRequest("S", "U", {"type": "object"}, 10, "m")
    assert a.submit_batch({"a": req, "b": req}) == "batch_1"
    assert [r["custom_id"] for r in client.calls[0]["requests"]] == ["a", "b"]
    out = a.fetch_batch("batch_1")
    assert out["a"].data == {"answer": "b", "score": 0} and out["a"].meta == {"batch": True}
    assert out["b"] is None
    client.status = "in_progress"
    assert a.fetch_batch("batch_1") is None


def test_anthropic_adapter_through_the_gateway(live):
    """End to end with the real adapter class and a fake SDK client: no key, no network."""
    client = FakeAnthropic(
        _message('{"answer": "claude", "score": 0.9}', tin=100, tout=10, cached=0)
    )
    adapters.register("anthropic", AnthropicAdapter(client=client))
    try:
        AIEngineConfig.objects.update_or_create(
            engine="moderation.screen",
            defaults={"adapter": "anthropic", "model": "claude-test", "enabled": True},
        )
        AIPricing.objects.create(model="claude-test", input_per_mtok=3, output_per_mtok=15)
        r = _call()
        assert r.ai_status == "ok" and r.data["answer"] == "claude"
        assert AICall.objects.get().adapter == "anthropic"
    finally:
        adapters.register("anthropic", AnthropicAdapter())
