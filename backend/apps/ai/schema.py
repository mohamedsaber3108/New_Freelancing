"""
Small output-schema validator for model answers.

Pydantic is not a direct dependency of this project (it is only pulled in by the optional
`anthropic` SDK), so engine output schemas are written as `Field` trees. The same tree gives the
JSON schema sent to the provider and the validation applied to the answer. Unknown keys are
dropped; a wrong type, a missing required key or an oversize value is a `SchemaError`, which
counts as a failed call (retry once, then the deterministic answer).

shortcut: no regex/format keywords and no unions. Upgrade to pydantic if the project adds it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

MAX_STR = 2000


class SchemaError(ValueError):
    pass


@dataclass(frozen=True)
class Field:
    kind: str  # str | int | num | bool | enum | list | obj | map (str -> str)
    required: bool = True
    nullable: bool = False
    max_len: int = MAX_STR
    choices: tuple = ()
    items: "Field | None" = None
    max_items: int = 50
    min_items: int = 0
    fields: dict = field(default_factory=dict)
    minimum: float | None = None
    maximum: float | None = None


def Str(required=True, nullable=False, max_len=MAX_STR):  # noqa: N802
    return Field("str", required, nullable, max_len=max_len)


def Int(required=True, nullable=False, minimum=None, maximum=None):  # noqa: N802
    return Field("int", required, nullable, minimum=minimum, maximum=maximum)


def Num(required=True, nullable=False, minimum=None, maximum=None):  # noqa: N802
    return Field("num", required, nullable, minimum=minimum, maximum=maximum)


def Bool(required=True, nullable=False):  # noqa: N802
    return Field("bool", required, nullable)


def Enum(*choices, required=True, nullable=False):  # noqa: N802
    return Field("enum", required, nullable, choices=tuple(choices))


def List(items: Field, required=True, max_items=50, min_items=0):  # noqa: N802
    return Field("list", required, items=items, max_items=max_items, min_items=min_items)


def Map(required=True, max_items=20, max_len=500):  # noqa: N802
    return Field("map", required, max_len=max_len, max_items=max_items)


def Obj(fields: dict, required=True, nullable=False):  # noqa: N802
    return Field("obj", required, nullable, fields=fields)


def to_json_schema(f: Field) -> dict:
    if f.kind == "obj":
        schema = {
            "type": "object",
            "properties": {k: to_json_schema(v) for k, v in f.fields.items()},
            "required": [k for k, v in f.fields.items() if v.required],
            "additionalProperties": False,
        }
    elif f.kind == "list":
        schema = {"type": "array", "items": to_json_schema(f.items)}
    elif f.kind == "map":
        schema = {"type": "object", "additionalProperties": {"type": "string"}}
    elif f.kind == "enum":
        schema = {"type": "string", "enum": list(f.choices)}
    else:
        schema = {
            "type": {"str": "string", "int": "integer", "num": "number", "bool": "boolean"}[f.kind]
        }
    if f.nullable:
        schema = {"anyOf": [schema, {"type": "null"}]}
    return schema


def validate(f: Field, value, path: str = "$"):
    if value is None:
        if f.nullable:
            return None
        raise SchemaError(f"{path}: null not allowed")
    if f.kind == "obj":
        if not isinstance(value, dict):
            raise SchemaError(f"{path}: expected object")
        out = {}
        for key, sub in f.fields.items():
            if key not in value:
                if sub.required:
                    raise SchemaError(f"{path}.{key}: missing")
                continue
            out[key] = validate(sub, value[key], f"{path}.{key}")
        return out
    if f.kind == "map":
        if not isinstance(value, dict) or len(value) > f.max_items:
            raise SchemaError(f"{path}: expected a small string map")
        if not all(
            isinstance(k, str) and isinstance(v, str) and len(v) <= f.max_len
            for k, v in value.items()
        ):
            raise SchemaError(f"{path}: map values must be short strings")
        return {k: v.strip() for k, v in value.items()}
    if f.kind == "list":
        if not isinstance(value, list):
            raise SchemaError(f"{path}: expected list")
        if not f.min_items <= len(value) <= f.max_items:
            raise SchemaError(f"{path}: {len(value)} items, allowed {f.min_items}-{f.max_items}")
        return [validate(f.items, v, f"{path}[{i}]") for i, v in enumerate(value)]
    if f.kind == "str":
        if not isinstance(value, str):
            raise SchemaError(f"{path}: expected string")
        if len(value) > f.max_len:
            raise SchemaError(f"{path}: longer than {f.max_len}")
        return value.strip()
    if f.kind == "enum":
        if value not in f.choices:
            raise SchemaError(f"{path}: {value!r} not in {list(f.choices)}")
        return value
    if f.kind == "bool":
        if not isinstance(value, bool):
            raise SchemaError(f"{path}: expected boolean")
        return value
    if f.kind in ("int", "num"):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise SchemaError(f"{path}: expected number")
        if f.kind == "int" and isinstance(value, float):
            if value != int(value):
                raise SchemaError(f"{path}: expected integer")
            value = int(value)
        if f.minimum is not None and value < f.minimum:
            raise SchemaError(f"{path}: below {f.minimum}")
        if f.maximum is not None and value > f.maximum:
            raise SchemaError(f"{path}: above {f.maximum}")
        return value
    raise SchemaError(f"{path}: unknown kind {f.kind}")
