#!/usr/bin/env python3
"""Checks plans.json and pricing-copy.json. Run: python3 validate.py"""
import json, pathlib, re
from decimal import Decimal as D
here = pathlib.Path(__file__).parent
cat = json.loads((here / "plans.json").read_text(encoding="utf-8"))
copy = json.loads((here / "pricing-copy.json").read_text(encoding="utf-8"))
err = []
LEVELS = [False, "first_step", "on_request", "ongoing", "full"]
def rank(kind, v):
    if kind == "bool": return int(v)
    if kind == "quota": return v
    if kind == "quota_or_unlimited": return float("inf") if v is None else v
    return LEVELS.index(v)
keys = [f["key"] for f in cat["features"]]
if len(keys) != len(set(keys)): err.append("duplicate feature key")
for f in cat["features"]:
    r = [rank(f["kind"], f["values"][p]) for p in ("free", "pro", "max")]
    if r != sorted(r): err.append(f"{f['key']}: a higher plan gives less")
    if not (f["label_ar"] and f["label_en"]): err.append(f"{f['key']}: missing text")
    if f["public"] and f["status_at_c7858cf"] != "exists": err.append(f"{f['key']}: public but not built")
for name, p in cat["plans"].items():
    for m, c in (("EG", "EGP"), ("INTL", "USD")):
        q = p["prices"][m][c]
        if D(q["annual"]) != 10 * D(q["monthly"]): err.append(f"{name} {m}: yearly is not 10 months")
if cat["markets"]["INTL"]["convert_from"] != "USD": err.append("foreign prices must start from USD")
for k in re.findall(r"\{([a-z_]+)\}", json.dumps(copy["plans"])):
    if k not in keys: err.append(f"copy uses unknown key {k}")
print("\n".join(err) or f"OK: {len(keys)} features, 3 plans")
raise SystemExit(bool(err))
