"""Paired appearance check. Reuse test poses and forces, repaint all letters or pens alike."""

import argparse
import csv
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

from calibrate import calibrated
from protocol import read
from sim import Trial


def repaint(row):
    sim = Trial(row["task"], int(row["seed"]), stress=True)
    # Repaint only the object geoms. The white pen bands stay white.
    rgb = np.array([197, 26, 208])
    for idx in np.flatnonzero(np.isin(sim.m.geom_bodyid, sim.ids)):
        if sim.m.geom_rgba[idx, :3].min() > 0.9:
            continue
        sim.m.geom_rgba[idx, :3] = rgb / 255
        sim.colors[idx] = np.rint(rgb * sim.light).astype(int).tolist()
    try:
        ok, mm, deg = sim.run(calibrated)
    except (ValueError, TimeoutError, cv2.error):
        ok, mm, deg = False, None, None
    return [row["task"], row["seed"], row["passed"], int(ok), mm, deg]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-j", type=int, default=4)
    parser.add_argument("--out", type=Path, default=Path("runs/same-color.csv"))
    args = parser.parse_args()
    cfg = read()
    with open("results/test.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["task"] in ("jepa", "marker")]
    for task in ("jepa", "marker"):
        if [int(r["seed"]) for r in rows if r["task"] == task] != cfg["test"]:
            raise ValueError(task)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with Pool(args.j) as pool, args.out.open("w") as f:
        results = pool.map(repaint, rows)
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["task", "seed", "original", "same_color", "mm", "deg"])
        out.writerows(results)
    for task in ("jepa", "marker"):
        print(task, sum(r[3] for r in results if r[0] == task), "/", len(cfg["test"]))
