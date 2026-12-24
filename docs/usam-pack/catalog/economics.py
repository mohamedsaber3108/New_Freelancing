#!/usr/bin/env python3
"""Plan economics. Change the inputs and run again: python3 economics.py
Prices: Claude Haiku 5.5, prompts up to 100k tokens, no caching assumed (official page, read 23 Dec 2026).
FX: Bank of Alexandria sell rate 53.87 (23 Dec 2026). Token sizes and the gateway fee are ASSUMPTIONS."""
import json, pathlib
IN, OUT = 0.10, 0.50            # USD per million tokens
FX, VAT = 53.87, 0.14
GW_PCT, GW_FIX_EGP = 0.03, 2.0  # assumption: replace with the bank's contract
SAFETY = 1.3                    # tokenizer and retries margin
unit = {"dalel_messages": (6000, 500), "dalel_applications": (16000, 3000), "dalel_smart_tasks": (10000, 2000)}
cost = {k: (i * IN + o * OUT) / 1e6 * SAFETY for k, (i, o) in unit.items()}
cat = json.loads((pathlib.Path(__file__).parent / "plans.json").read_text(encoding="utf-8"))
feat = {f["key"]: f["values"] for f in cat["features"]}
def net_egp(p): return (p / (1 + VAT) - p * GW_PCT - GW_FIX_EGP) / FX
def net_usd(p): return p * (1 - GW_PCT) - GW_FIX_EGP / FX
print("cost per unit USD:", {k: round(v, 5) for k, v in cost.items()})
bad = False
for plan in ("pro", "max"):
    full = sum(cost[k] * feat[k][plan] for k in cost)
    cap = float(cat["plans"][plan]["ai_cost_cap_usd"])
    eg = cat["plans"][plan]["prices"]["EG"]["EGP"]; us = cat["plans"][plan]["prices"]["INTL"]["USD"]
    rows = {"EG monthly": net_egp(float(eg["monthly"])), "EG annual /12": net_egp(float(eg["annual"])) / 12,
            "USD monthly": net_usd(float(us["monthly"])), "USD annual /12": net_usd(float(us["annual"])) / 12}
    print(f"\n{plan}: full use ${full:.2f}, hard cap ${cap:.2f}")
    for k, n in rows.items():
        print(f"  {k:15} net ${n:.2f}  left at full use ${n-full:.2f}  left at the cap ${n-cap:.2f}")
        bad |= n <= cap
    if full > cap: bad = True
for name, m in (("10M", 10), ("25M", 25)):
    print(f"\nfile promise {name} raw tokens (90% in, 10% out): ${m*.9*IN + m*.1*OUT:.2f}")
print("\nRESULT:", "FAIL" if bad else "OK: every price covers the hard cap")
raise SystemExit(bad)
