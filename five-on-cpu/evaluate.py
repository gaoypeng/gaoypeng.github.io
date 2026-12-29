"""Run the frozen RGB policy and optionally save physical poses for video."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
from pathlib import Path
from multiprocessing import Pool
import csv
import argparse
import json
import time
import xml.etree.ElementTree as ET
import numpy as np
import cv2
from protocol import read, TASKS
from sim import Trial
from calibrate import calibrated


def trial(job):
    task, seed, index, record = job
    sim = Trial(task, seed, stress=True)
    reset = {}
    tree = ET.fromstring(sim.xml)
    for name in sim.objs:
        body = tree.find(f".//body[@name='{name}']")
        colors = list(dict.fromkeys(g.get("rgba") for g in body.iter("geom")))
        reset[name] = dict(
            xy_mm=[round(1000 * float(v), 3) for v in body.get("pos").split()[:2]],
            yaw_rad=float(body.get("euler").split()[2]),
            rgb=[
                [round(float(v) * 255) for v in color.split()[:3]] for color in colors
            ],
        )
    poses = []
    if record:
        advance = sim.send

        def capture(command):
            advance(command)
            poses.append(sim.d.qpos.copy())

        sim.send = capture
    error = ""
    try:
        ok, mm, deg = sim.run(calibrated)
    except (cv2.error, ValueError, TimeoutError) as exc:
        ok, mm, deg = False, None, None
        error = str(exc)
    if record:
        Path("runs").mkdir(exist_ok=True)
        np.savez_compressed(
            f"runs/{task}-{index}.npz", xml=sim.xml, qpos=poses, seed=seed, passed=ok
        )
    return {
        "task": task,
        "index": index,
        "seed": seed,
        "passed": int(ok),
        "mm": mm,
        "deg": deg,
        "frames": sim.t,
        "images": len(sim.reads),
        "events": json.dumps(sim.events),
        "returns": json.dumps(sim.returns),
        "error": error,
        "initial": json.dumps(reset, separators=(",", ":")),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=["development", "test"], default="test")
    p.add_argument("--video-only", action="store_true")
    p.add_argument("--out", type=Path, default=Path("runs/recheck.csv"))
    p.add_argument("-j", type=int, default=4)
    args = p.parse_args()
    cfg = read()
    seeds = cfg[args.split]
    if args.video_only and args.split != "test":
        p.error("Video uses the held-out test split")
    jobs = [
        (t, seed, i, args.split == "test" and i < 16)
        for i, seed in enumerate(seeds)
        for t in TASKS
        if not args.video_only or i < 16
    ]
    start = time.monotonic()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with Pool(args.j) as pool, args.out.open("w") as f:
        for i, row in enumerate(pool.imap(trial, jobs)):
            if not i:
                out = csv.DictWriter(f, row, lineterminator="\n")
                out.writeheader()
            out.writerow(row)
            f.flush()
    print(len(jobs), "trials in", round(time.monotonic() - start, 1), "seconds")


if __name__ == "__main__":
    main()
