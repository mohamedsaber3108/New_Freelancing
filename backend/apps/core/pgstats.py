"""Slow-query report from pg_stat_statements (spec 13 task 7, Req 3.3).

PostgreSQL only. Returns None on any other database, or when the extension is not enabled
(see deploy/observability/postgres-tuning.md for the two settings that turn it on).
"""

from __future__ import annotations

from django.db import connection

SQL = """
SELECT left(query, 200), calls, round(total_exec_time::numeric, 1),
       round(mean_exec_time::numeric, 2), rows
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT %s
"""


def slow_query_report(limit: int = 20) -> list[dict] | None:
    if connection.vendor != "postgresql":
        return None
    try:
        with connection.cursor() as cur:
            cur.execute(SQL, [limit])
            rows = cur.fetchall()
    except Exception:  # noqa: BLE001 - extension missing or no privilege
        return None
    return [
        {"query": q, "calls": c, "total_ms": float(t), "mean_ms": float(m), "rows": r}
        for q, c, t, m, r in rows
    ]
