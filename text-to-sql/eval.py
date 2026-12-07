import json
import pathlib
import time
from text2sql import ask_sql, run

HERE = pathlib.Path(__file__).resolve().parent
TESTS_FILE = HERE / "tests.jsonl"

cases = [json.loads(line) for line in open(TESTS_FILE, encoding="utf-8") if line.strip()]
correct = 0

for i, c in enumerate(cases, 1):
    try:
        gold = sorted(map(tuple, run(c["gold_sql"])[1]))
        pred_sql = ask_sql(c["question"])
        got = sorted(map(tuple, run(pred_sql)[1]))
        if got == gold:
            correct += 1
            print(f"[{i:02d}/{len(cases)}] PASS: {c['question']}")
        else:
            print(f"[{i:02d}/{len(cases)}] FAIL: {c['question']}")
            print(f"   Pred SQL: {pred_sql}")
            print(f"   Got:      {got[:3]}")
            print(f"   Expected: {gold[:3]}")
    except Exception as e:
        print(f"[{i:02d}/{len(cases)}] ERROR: {c['question']} -> {type(e).__name__}: {e}")
    time.sleep(3)  

print(f"\nFinal v1 Score: {correct}/{len(cases)} correct")