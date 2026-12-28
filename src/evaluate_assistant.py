"""Score the assistant: does its SQL return the same numbers as a hand-written answer?

Needs LLM_API_KEY and LLM_MODEL. Usage: python src/evaluate_assistant.py
"""
import json
from pathlib import Path

import assistant as a

CASES = json.loads((Path(__file__).resolve().parents[1] / "tests/eval_questions.json").read_text(encoding="utf-8"))


def values(df):
    """All cells, rounded, ignoring column names and order."""
    return {round(float(v), 1) if isinstance(v, (int, float)) else str(v) for row in df.values.tolist() for v in row}


def main():
    con, passed = a.connect(), 0
    for c in CASES:
        try:
            sql, got = a.answer(con, c["question"])
            # every expected value must appear; extra columns are fine
            ok = got is None if c["sql"] is None else got is not None and values(a.run_safe(con, c["sql"])) <= values(got)
        except Exception as e:  # a failed question is a failed case, not a crash
            ok, sql = False, f"{type(e).__name__}: {e}"
        passed += ok
        print("PASS" if ok else "FAIL", "|", c["question"], "" if ok else f"\n     {sql}")
    print(f"\n{passed}/{len(CASES)} correct")


if __name__ == "__main__":
    main()
