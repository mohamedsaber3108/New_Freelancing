"""
Output schemas for model answers, as Pydantic v2 models (one model per engine answer).

Engines declare their answer with the small builders below (`Obj`, `Str`, `List`, ...). `Obj(...)`
returns a real `pydantic.BaseModel` subclass, so validation is `Model.model_validate` and the JSON
schema sent to the provider is derived from the same model (`to_json_schema`). The contract is
unchanged from the earlier hand-written validator: unknown keys are dropped, strings are stripped,
a wrong type, a missing required key, a null in a non-nullable slot or an oversize value is a
`SchemaError` (a failed call: retry once, then the deterministic answer). An integer slot accepts
a whole float (2.0 -> 2); booleans are never numbers. The provider schema stays minimal (type,
properties, required, items, enum, anyOf, additionalProperties) because providers reject most
other keywords; the size limits are enforced here on the answer.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Optional, Union

from pydantic import BaseModel, BeforeValidator, ConfigDict
from pydantic import Field as PField
from pydantic import ValidationError, WithJsonSchema, create_model

MAX_STR = 2000

Schema = type[BaseModel]


class SchemaError(ValueError):
    pass


# A builder returns (annotation, required). `Obj` turns a dict of them into a model.
Spec = tuple


def _str(max_len: int):
    def check(v):
        if not isinstance(v, str):
            raise ValueError("expected string")
        if len(v) > max_len:
            raise ValueError(f"longer than {max_len}")
        return v.strip()

    return check


def _number(integer: bool, minimum, maximum):
    def check(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError("expected number")
        if integer and isinstance(v, float):
            if v != int(v):
                raise ValueError("expected integer")
            v = int(v)
        if minimum is not None and v < minimum:
            raise ValueError(f"below {minimum}")
        if maximum is not None and v > maximum:
            raise ValueError(f"above {maximum}")
        return v

    return check


def _bool(v):
    if not isinstance(v, bool):
        raise ValueError("expected boolean")
    return v


def _list(v):
    if not isinstance(v, list):
        raise ValueError("expected list")
    return v


def _map(max_items: int, max_len: int):
    def check(v):
        if not isinstance(v, dict) or len(v) > max_items:
            raise ValueError("expected a small string map")
        if not all(
            isinstance(k, str) and isinstance(x, str) and len(x) <= max_len for k, x in v.items()
        ):
            raise ValueError("map values must be short strings")
        return {k: x.strip() for k, x in v.items()}

    return check


def _spec(annotation, required: bool, nullable: bool) -> Spec:
    return (Optional[annotation] if nullable else annotation, required)


def Str(required=True, nullable=False, max_len=MAX_STR) -> Spec:  # noqa: N802
    t = Annotated[str, BeforeValidator(_str(max_len)), WithJsonSchema({"type": "string"})]
    return _spec(t, required, nullable)


def Int(required=True, nullable=False, minimum=None, maximum=None) -> Spec:  # noqa: N802
    t = Annotated[
        int, BeforeValidator(_number(True, minimum, maximum)), WithJsonSchema({"type": "integer"})
    ]
    return _spec(t, required, nullable)


def Num(required=True, nullable=False, minimum=None, maximum=None) -> Spec:  # noqa: N802
    t = Annotated[
        Union[int, float],
        BeforeValidator(_number(False, minimum, maximum)),
        WithJsonSchema({"type": "number"}),
    ]
    return _spec(t, required, nullable)


def Bool(required=True, nullable=False) -> Spec:  # noqa: N802
    t = Annotated[bool, BeforeValidator(_bool), WithJsonSchema({"type": "boolean"})]
    return _spec(t, required, nullable)


def Enum(*choices, required=True, nullable=False) -> Spec:  # noqa: N802
    t = Annotated[
        Literal[choices],  # type: ignore[valid-type]
        WithJsonSchema({"type": "string", "enum": list(choices)}),
    ]
    return _spec(t, required, nullable)


def List(items, required=True, max_items=50, min_items=0) -> Spec:  # noqa: N802
    t = Annotated[
        list[_as_spec(items)[0]],  # type: ignore[valid-type]
        BeforeValidator(_list),
        PField(min_length=min_items, max_length=max_items),
    ]
    return (t, required)


def Map(required=True, max_items=20, max_len=500) -> Spec:  # noqa: N802
    t = Annotated[
        dict[str, str],
        BeforeValidator(_map(max_items, max_len)),
        WithJsonSchema({"type": "object", "additionalProperties": {"type": "string"}}),
    ]
    return (t, required)


_MODEL_COUNT = 0
_NESTED: dict = {}


def Obj(fields: dict, required=True, nullable=False) -> Schema:  # noqa: N802
    """A Pydantic model for an object answer. Used as a field spec too (see `_as_spec`)."""
    global _MODEL_COUNT
    _MODEL_COUNT += 1
    defs = {}
    for key, spec in fields.items():
        annotation, req = _as_spec(spec)
        # "f_<key>" avoids clashing with BaseModel attributes (schema, json, copy ...); the alias
        # is the real key in the answer.
        defs[f"f_{key}"] = (
            annotation,
            PField(..., alias=key) if req else PField(None, alias=key),
        )
    model = create_model(
        f"Answer{_MODEL_COUNT}",
        __config__=ConfigDict(extra="ignore", populate_by_name=False),
        **defs,
    )
    _NESTED[model] = (required, nullable)  # read by _as_spec when this model is nested
    return model


def _as_spec(spec) -> Spec:
    if isinstance(spec, tuple):
        return spec
    # a nested Obj
    required, nullable = _NESTED[spec]
    return _spec(spec, required, nullable)


_KEEP = ("type", "properties", "required", "items", "enum", "anyOf", "additionalProperties")


def _clean(node: Any, defs: dict) -> Any:
    if "$ref" in node:
        return _clean(defs[node["$ref"].rsplit("/", 1)[-1]], defs)
    out: dict = {}
    for key in _KEEP:
        if key not in node:
            continue
        value = node[key]
        if key == "properties":
            out[key] = {k: _clean(v, defs) for k, v in value.items()}
        elif key == "items":
            out[key] = _clean(value, defs)
        elif key == "anyOf":
            out[key] = [_clean(v, defs) for v in value]
        elif key == "additionalProperties" and isinstance(value, dict):
            out[key] = _clean(value, defs)
        else:
            out[key] = value
    if "properties" in out:
        out.setdefault("required", [])
        out["additionalProperties"] = False
    return out


def to_json_schema(schema: Schema) -> dict:
    raw = schema.model_json_schema(by_alias=True)
    return _clean(raw, raw.get("$defs", {}))


def validate(schema: Schema, value):
    try:
        model = schema.model_validate(value)
    except ValidationError as exc:
        err = exc.errors()[0]
        path = "$" + "".join(f".{p}" if isinstance(p, str) else f"[{p}]" for p in err["loc"])
        raise SchemaError(f"{path}: {err['msg']}") from None
    return model.model_dump(by_alias=True, exclude_unset=True)
