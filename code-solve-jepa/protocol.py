"""Lock a random, ordered sample before evaluation, with explicit development exclusions."""

import hashlib
import json
from pathlib import Path
import random
import secrets

SOURCE = (
    "policy.py",
    "calibrate.py",
    "scene.py",
    "sim.py",
    "protocol.py",
    "evaluate.py",
)
MANIFEST = Path("results/manifest.json")
TASKS = ("jepa", "cube", "marker", "airpods", "tracking")


def hashes():
    return {
        name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in SOURCE
    }


def sample(entropy):
    # Keep this test disjoint from V1.1 and any standalone fresh batches.
    return random.Random(entropy).sample(range(2000000000, 3000000000), 100)


def read():
    cfg = json.loads(MANIFEST.read_text())
    if cfg["sha256"] != hashes() or cfg["test"] != sample(cfg["entropy"]):
        raise ValueError("Source or seed list differs from the frozen protocol")
    return cfg


if __name__ == "__main__":
    token = secrets.token_hex(16)
    config = dict(
        sha256=hashes(),
        entropy=token,
        test=sample(token),
        development=list(range(33001, 33061)),
        tasks=TASKS,
        stress=True,
        video="First 16 test seeds per task in order, including failures",
    )
    with MANIFEST.open("x") as f:
        json.dump(config, f, indent=2)
        f.write("\n")
