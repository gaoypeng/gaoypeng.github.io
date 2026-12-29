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
W, H, TOP, MOTION, N = 1920, 800, 176, 326, 356
PAPER, INK, BLUE, MUTE = "#f9faf8", "#152637", "#1558c6", "#4d6478"
HEADINGS = (
    "Spell JEPA",
    "Turn one face 90°",
    "Stand two markers in a cup",
    "Stow the earbud",
    "Put J back after each push",
)
SUBTITLES = (
    "Random colors, order, positions and angles",
    "Random face colors, position and angle",
    "Colors, spacing and tilt vary across trials",
    "Start on either side, then close the lid",
    "Four pushes with random timing, direction and force",
)


@lru_cache(None)
def font(n, style="-Bold"):
    return ImageFont.truetype("DejaVuSans" + style + ".ttf", round(n * 1.5))


def ease(u):
    return 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, u)))


def header(k, score, nbytes):
    canvas = Image.new("RGB", (W, 1080), PAPER)
    p = ImageDraw.Draw(canvas)
    p.text((54, 78), f"{k + 1:02}", BLUE, font(41), anchor="lm")
    p.line((162, 36, 162, 142), "#ccd6de", 2)
    p.text((204, 64), HEADINGS[k], INK, font(40), anchor="lm")
    p.text((205, 130), SUBTITLES[k], MUTE, font(21, ""), anchor="lm")
    for x, val, cap, color in [
        (1486, f"{nbytes:,} B", "Shared policy", INK),
        (1858, score, "Test passes", BLUE),
    ]:
        p.text((x, 67), val, color, font(39), anchor="rm")
        p.text((x, 129), cap, MUTE, font(20, ""), anchor="rm")
    p.text((54, 1031), "gaoypeng.github.io/code-solve-jepa", INK, font(22), anchor="lm")
    p.text(
        (1866, 1031),
        "MuJoCo simulation   /   CPU   /   Accelerated",
        MUTE,
        font(20, ""),
        anchor="rm",
    )
    return canvas


def frame(k, t, layers, base, rows):
    zoom = 1 + ease((t - 54) / 34) + 2 * ease((t - 124) / 36)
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
        u = max(0, min(t - (MOTION - len(layer)), len(layer) - 1))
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
        if W - x < 75 or H - y < 45:
            continue
        x0, y0 = x + 15, TOP + y + 14
        if t >= MOTION - 2:
            ok = rows[i]["passed"] == "1"
            color = "#087b62" if ok else "#b53528"
            p.rounded_rectangle((x0, y0, x0 + 36, y0 + 33), 9, fill=color)
            if ok:
                p.line((x0 + 7, y0 + 16, x0 + 15, y0 + 24, x0 + 29, y0 + 9), "white", 5)
            else:
                p.line((x0 + 9, y0 + 8, x0 + 27, y0 + 26), "white", 5)
                p.line((x0 + 9, y0 + 26, x0 + 27, y0 + 8), "white", 5)
                if k == 3 and float(rows[i]["deg"] or 0) >= 4:
                    p.rounded_rectangle(
                        (x0 + 39, y0 - 1, x0 + 217, y0 + 34), 6, fill=PAPER
                    )
                    p.text(
                        (x0 + 45, y0 + 16),
                        f"Lid {float(rows[i]['deg']):.1f}° > 4°",
                        color,
                        font(16),
                        anchor="lm",
                    )
        elif w >= 818 and W - x >= 312 and H - y >= 75:
            sz = 18 if w > 1218 else 14
            p.rounded_rectangle(
                (
                    x0 - 3,
                    y0 - 3,
                    x0 + round(15 * font(sz, "Mono").getlength("0")) + 15,
                    y0 + sz + 17,
                ),
                7,
                fill=PAPER,
            )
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
        p.rectangle((x, 976, x + 378, 981), "#dce3e9")
        if j <= k:
            progress = 1 if j < k else t / (N - 1)
            p.rectangle((x, 976, x + round(378 * progress), 981), BLUE)
    for j, val in enumerate([1, 4, 16]):
        x = 813 + 84 * j
        active = j == (0 if zoom < 1.5 else 1 if zoom < 3 else 2)
        p.text(
            (x, 1032), str(val), BLUE if active else "#8194a7", font(22), anchor="mm"
        )
        if j != 2:
            p.text((x + 41, 1032), "→", "#8194a7", font(18, ""), anchor="mm")
    p.text((1029, 1032), "trials", MUTE, font(19, ""), anchor="lm")
    return canvas


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path("/tmp/mosaic60"))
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
                "1920x1080",
                "-r",
                "60",
                "-i",
                "-",
                "-an",
                "-c:v",
                "libx264",
                "-threads",
                "3",
                "-preset",
                "veryfast",
                "-profile:v",
                "high",
                "-level:v",
                "4.2",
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
        for t in [0, 46, 70, 100, 154, 178, 236, 292, 348] if args.stills else range(N):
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
