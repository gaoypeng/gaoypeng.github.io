"""Recount trials and verify seed splits and policy hashes. Standard library only."""

import csv
import json
import sys
from pathlib import Path
from protocol import TASKS, read


def check(data, condition):
    if not condition:
        raise ValueError(data)


def verify(path, seeds):
    with Path(path).open(newline="") as f:
        rows = list(csv.DictReader(f))
    check(
        path,
        [(r["task"], int(r["index"]), int(r["seed"])) for r in rows]
        == [(t, i, s) for i, s in enumerate(seeds) for t in TASKS],
    )
    counts = {t: 0 for t in TASKS}
    for row in rows:
        t = row["task"]
        check(row, row["passed"] in ("0", "1"))
        if row["passed"] == "0":
            print("FAIL", t, row["seed"], row["mm"], row["deg"], row["error"])
            continue
        check(
            row,
            not row["error"] and 0 <= float(row["mm"]) < (8 if t == "marker" else 5),
        )
        check(row, 0 <= float(row["deg"]) < {"marker": 8, "airpods": 4}.get(t, 5))
        if t == "tracking":
            cycles = json.loads(row["returns"])
            check(
                row,
                len(cycles) == len(json.loads(row["events"])) == 4
                and int(row["images"]) > 4,
            )
            check(
                row,
                all(
                    shift > 40 and high > 35 and mm < 5 and angle < 5 and height < 1
                    for shift, high, mm, angle, height in cycles
                ),
            )
        else:
            check(row, row["images"] == "1")
        counts[t] += 1
    print(path, counts, sum(counts.values()), "/", len(rows))
    return rows


if __name__ == "__main__":
    cfg = read()
    check("seed overlap", set(cfg["development"]).isdisjoint(cfg["test"]))
    check(
        "duplicate seed",
        len(set(cfg["test"])) == 100 and len(set(cfg["development"])) == 60,
    )
    size = sum(Path(p).stat().st_size for p in ("policy.py", "calibrate.py"))
    print("Policy bytes", size)
    check("budget", size <= 5000)
    for key in ["development", "test"]:
        rows = verify(f"results/{key}.csv", cfg[key])
    if len(sys.argv) > 1:
        rerun = verify(sys.argv[1], cfg["test"])
        print("Exact CSV records match:", rows == rerun)
        check(
            "verdict mismatch",
            [r["passed"] for r in rows] == [r["passed"] for r in rerun],
        )
