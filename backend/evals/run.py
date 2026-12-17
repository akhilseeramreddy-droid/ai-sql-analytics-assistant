"""Execution accuracy with a real LLM: python -m evals.run
A case passes when the generated query returns the same rows (as numbers/strings, order-insensitive) as the reference."""
import json
import time
from pathlib import Path

from app import db, llm, safety
from app.main import SQL_SYSTEM, parse_sql


def norm(rows):
    return sorted(tuple(round(v, 2) if isinstance(v, float) else v for v in r) for r in rows)

schema, tables = db.schema_text()
cases = json.loads((Path(__file__).parent / "cases.json").read_text())
passed = 0
for case in cases:
    try:
        sql = safety.validate(parse_sql(llm.complete(f"{SQL_SYSTEM}today.\n\nSchema:\n{schema}", case["question"])), tables, 10000)
        ok = norm(db.run(sql)[1]) == norm(db.run(case["reference"])[1])
    except Exception as exc:  # noqa: BLE001 - report any failure as a failed case
        ok, sql = False, f"error: {exc}"
    passed += ok
    print("PASS" if ok else "FAIL", case["question"], "" if ok else f"\n   {sql}")
    time.sleep(5)  # free-tier pacing
print(f"execution accuracy: {passed}/{len(cases)}")
