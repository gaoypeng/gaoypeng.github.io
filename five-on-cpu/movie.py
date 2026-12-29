"""Compose five chapters from unfiltered held-out rollouts. Run after views.py."""

import argparse
import csv
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from protocol import TASKS, read

cv2.setNumThreads(1)
W, H, TOP, MOTION, N = 1280, 532, 118, 163, 178
PAPER, INK, BLUE, MUTE = "#f9faf8", "#152637", "#1558c6", "#4d6478"
HEADINGS = (
    "Spell JEPA",
    "Turn a cube face 90°",
    "Place two markers",
    "Stow the earbud",
    "Recover J four times",
)
SUBTITLES = (
    "Random order, position and angle",
    "Random start position and angle",
    "Two independently placed markers",
    "Random position and angle, then close the lid",
    "Random push times, directions and forces",
)


@lru_cache(None)
def font(n, style="-Bold"):
    return ImageFont.truetype("DejaVuSans" + style + ".ttf", n)


def ease(u):
    return 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, u)))


def header(k, score, nbytes):
    canvas = Image.new("RGB", (W, 720), PAPER)
    p = ImageDraw.Draw(canvas)
    p.text((36, 52), f"{k + 1:02}", BLUE, font(41), anchor="lm")
    p.line((108, 24, 108, 95), "#ccd6de", 2)
    p.text((136, 44), HEADINGS[k], INK, font(43), anchor="lm")
    p.text((137, 87), SUBTITLES[k], MUTE, font(21, ""), anchor="lm")
    for x, val, cap, color in [
        (991, f"{nbytes:,} B", "Shared policy", INK),
        (1239, score, "Test passes", BLUE),
    ]:
        p.text((x, 45), val, color, font(39), anchor="rm")
        p.text((x, 86), cap, MUTE, font(20, ""), anchor="rm")
    p.text((36, 687), "gaoypeng.github.io/five-on-cpu", INK, font(22), anchor="lm")
    p.text(
        (1244, 687),
        "MuJoCo simulation   /   CPU   /   Accelerated",
        MUTE,
        font(20, ""),
        anchor="rm",
    )
    return canvas


def cut(t, start):
    # All streams reach their final state together. Hold newly revealed resets
    # briefly so that the initial conditions remain legible during the zoom.
    return min(
        MOTION - 1, round(max(0, t - start) * (MOTION - 1) / (MOTION - 1 - start))
    )


def frame(k, t, layers, base, rows):
    zoom = 1 + ease((t - 27) / 17) + 2 * ease((t - 62) / 18)
    canvas = base.copy()
    img = np.empty((H, W, 3), dtype="uint8")
    bounds = []
    for i, layer in enumerate(layers):
        col = (i % 2) + 2 * ((i // 4) % 2)
        row = (i // 2 % 2) + 2 * (i // 8)
        x, y = round(col * W / zoom), round(row * H / zoom)
        if x >= W or y >= H:
            continue
        w, h = round((col + 1) * W / zoom) - x, round((row + 1) * H / zoom) - y
        u = cut(t, 0 if i == 0 else 38 if i < 4 else 75)
        arr = layer[u]
        if not arr[0, 0].any():
            raise ValueError(f"Empty layer {k}/{i}/{u}")
        if (w, h) != (arr.shape[1], arr.shape[0]):
            arr = cv2.resize(
                arr,
                (w, h),
                interpolation=cv2.INTER_AREA if w <= arr.shape[1] else cv2.INTER_LINEAR,
            )
        right, lower = min(x + w, W), min(y + h, H)
        img[y:lower, x:right] = arr[: lower - y, : right - x]
        bounds.append((i, x, y, w, h))
    canvas.paste(Image.fromarray(img), (0, TOP))
    p = ImageDraw.Draw(canvas)
    for i, x, y, w, h in bounds:
        if x:
            p.line((x, TOP + y, x, TOP + min(H, y + h) - 1), "#fcfdfd", 3)
        if y:
            p.line((x, TOP + y, min(W, x + w) - 1, TOP + y), "#fcfdfd", 3)
        if W - x < 50 or H - y < 30:
            continue
        x0, y0 = x + 10, TOP + y + 9
        if t >= MOTION - 2:
            ok = rows[i]["passed"] == "1"
            color = "#087b62" if ok else "#b53528"
            p.rounded_rectangle((x0, y0, x0 + 24, y0 + 22), 6, fill=color)
            if ok:
                p.line((x0 + 5, y0 + 11, x0 + 10, y0 + 16, x0 + 19, y0 + 6), "white", 3)
            else:
                p.line((x0 + 6, y0 + 5, x0 + 18, y0 + 17), "white", 3)
                p.line((x0 + 6, y0 + 17, x0 + 18, y0 + 5), "white", 3)
        elif w >= 545 and W - x >= 208 and H - y >= 50:
            sz = 18 if w > 812 else 14
            p.text(
                (x0 + 6, y0 + 6),
                "Seed " + rows[i]["seed"],
                MUTE,
                font(sz, "Mono"),
                anchor="lt",
            )
        else:
            p.text((x0 + 2, y0 + 2), f"{i + 1:02}", MUTE, font(14, "Mono"), anchor="lt")
    for j in range(5):
        x = round(j * W / 5)
        p.rectangle((x, 650, x + 252, 653), "#dce3e9")
        if j <= k:
            progress = 1 if j < k else t / (N - 1)
            p.rectangle((x, 650, x + round(252 * progress), 653), BLUE)
    for j, val in enumerate([1, 4, 16]):
        x = 542 + 56 * j
        active = j == (0 if zoom < 1.5 else 1 if zoom < 3 else 2)
        p.text((x, 688), str(val), BLUE if active else "#8194a7", font(22), anchor="mm")
        if j != 2:
            p.text((x + 27, 688), "→", "#8194a7", font(18, ""), anchor="mm")
    p.text((686, 688), "trials", MUTE, font(19, ""), anchor="lm")
    return canvas


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path("/tmp/mosaic"))
    p.add_argument("--stills", type=Path)
    p.add_argument("--tasks", nargs="+", choices=TASKS, default=TASKS)
    p.add_argument("--out", type=Path, default=Path("media/demo.mp4"))
    args = p.parse_args()
    cfg = read()
    with open("results/test.csv") as f:
        rows = list(csv.DictReader(f))
    size = sum(Path(n).stat().st_size for n in ("policy.py", "calibrate.py"))
    if args.stills:
        args.stills.mkdir(parents=True, exist_ok=True)
    else:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        enc = subprocess.Popen(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "1280x720",
                "-r",
                "30",
                "-i",
                "-",
                "-an",
                "-c:v",
                "libx264",
                "-threads",
                "3",
                "-preset",
                "fast",
                "-crf",
                "16",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(args.out),
            ],
            stdin=subprocess.PIPE,
        )
    for task in args.tasks:
        k = TASKS.index(task)
        selected = [r for r in rows if r["task"] == task]
        if [int(r["seed"]) for r in selected] != cfg["test"]:
            raise ValueError("wrong seed order")
        for i in range(16):
            with np.load(f"runs/{task}-{i}.npz") as z:
                if int(z["seed"]) != cfg["test"][i] or int(z["passed"]) != int(
                    selected[i]["passed"]
                ):
                    raise ValueError("rollout mismatch")
        score = f"{sum(int(r['passed']) for r in selected)}/100"
        print(task, score, flush=True)
        layers = [
            np.load(args.root / f"{task}-{i}.npy", mmap_mode="r") for i in range(16)
        ]
        base = header(k, score, size)
        for t in [0, 23, 35, 50, 77, 89, 118, 146, 174] if args.stills else range(N):
            image = frame(k, t, layers, base, selected)
            if args.stills:
                image.save(args.stills / f"{task}-{t}.jpg", quality=94)
            else:
                enc.stdin.write(image.tobytes())
    if not args.stills:
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Encoding error")


if __name__ == "__main__":
    main()
