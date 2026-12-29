"""Run another random batch with the same frozen policy and stress distribution."""

import argparse
import csv
import random
import secrets
from multiprocessing import Pool
from pathlib import Path

from evaluate import trial
from protocol import TASKS, read
from audit import verify


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-n", type=int, default=10, help="new seeds per task")
    parser.add_argument("-j", type=int, default=4)
    parser.add_argument("--key", help="supply any string to replay a batch")
    args = parser.parse_args()
    read()
    if args.n <= 0 or args.j <= 0:
        parser.error("positive counts required")
    key = args.key or secrets.token_hex(16)
    print("Fresh batch key:", key, flush=True)
    seeds = random.Random(key).sample(range(1000000000, 2000000000), args.n)
    path = Path(f"runs/fresh-{seeds[0]}-{args.n}.csv")
    path.parent.mkdir(exist_ok=True)
    path.with_suffix(".txt").write_text(key)
    jobs = [(t, s, i, False) for i, s in enumerate(seeds) for t in TASKS]
    with Pool(args.j) as pool, path.open("w") as f:
        for i, row in enumerate(pool.imap(trial, jobs)):
            if not i:
                log = csv.DictWriter(f, row, lineterminator="\n")
                log.writeheader()
            log.writerow(row)
    verify(path, seeds)
