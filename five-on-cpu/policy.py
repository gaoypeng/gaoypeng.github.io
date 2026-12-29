"""Five tabletop controllers. No learned weights or state queries."""

from math import cos, pi, sin

import cv2
import numpy as np


def play(task, see, send):
    # Per tool: XYZ mm, local Z/X/Y rotations (rad), half-aperture mm.
    q = np.array([[-275.0, -85, 165, 0, 0, 0, 40], [275.0, -85, 165, 0, 0, 0, 40]])
    t = 0

    def go(i, n, **kw):
        """Smoothstep from the previous command over n control ticks."""
        nonlocal t
        p = q[i].copy()
        r = p.copy()
        for k, v in kw.items():
            r["xyzabcf".index(k)] = v
        for j in range(1, n + 1):
            u = j / n
            q[i] = p + (r - p) * (3 - 2 * u) * u * u
            send(q)
        t += n

    im = see()

    def find(k, u=0, v=0):
        # Calibrated 1 mm/px. Axes are within 45 degrees of nominal.
        c = np.array(
            [
                (37, 107, 230),
                (30, 176, 106),
                (224, 48, 74),
                (248, 183, 28),
                (251, 103, 20),
                (246, 246, 246),
            ][k]
        )
        m = cv2.inRange(im, (c - 24).astype(float), (c + 24).astype(float))
        pixels = cv2.findNonZero(m)
        if pixels is None:
            raise ValueError("object missing")
        (x, y), _, a = cv2.minAreaRect(pixels)
        a = ((45 - a) % 90 - 45) * pi / 180
        return x - 300 + u * cos(a) - v * sin(a), 200 - y + u * sin(a) + v * cos(a), a

    def pick(i, x, y, a, h, w, g):
        go(i, 23, x=x, y=y, a=a, f=w)
        go(i, 19, z=h)
        go(i, 9, f=g)

    def place(i, x, y, z, w):
        go(i, 25, x=x, y=y, a=0)
        go(i, 18, z=z)
        go(i, 9, f=w)
        go(i, 18, z=165)

    def letter(k):
        i = k // 2
        u, v = [(17, 9), (-17, 11), (-17, -14), (-17, -14)][k]
        x, y, a = find(k, u, v)
        pick(i, x, y, a, 7, 10, 3)
        go(i, 16, z=96)
        place(i, -135 + 90 * k + u, -95 + v, 8, 10)

    if task == "jepa":
        for k in range(4):
            letter(k)
            # Park the left palm outside the right approach corridor.
            if k == 1:
                go(0, 18, x=-275, y=-85)
    elif task == "tracking":
        # Poll for displacement, then reacquire after sliding stops.
        while t < 930:
            im = see()
            x, y, a = find(0)
            if y > -70:
                go(0, 15)
                im = see()
                letter(0)
                go(0, 16, x=-275, y=-85)
            else:
                go(0, 9)
    elif task == "cube":
        x, y, a = find(4)
        pick(0, x - 11 * cos(a), y - 11 * sin(a), a + pi / 2, 30, 39, 27)
        go(0, 24, x=-11, y=0, z=132, a=pi / 2)
        go(1, 23, x=21, y=0, a=pi / 2, f=39)
        go(1, 10, z=132)
        go(1, 10, f=27)
        go(1, 38, c=-pi / 2)
        go(1, 10, f=40)
        go(1, 21, x=215)
        go(0, 22, z=30)
        go(0, 10, f=40)
        go(0, 20, z=165)
    elif task == "marker":
        for i in range(2):
            pick(i, *find(i * 2, 0, 24), 8, 16, 6)
            go(i, 22, z=182)
            go(i, 27, a=0, b=pi / 2)
            go(i, 22, x=34 * i - 17, y=40)
            go(i, 20, z=98)
            go(i, 10, f=13)
            go(i, 19, z=199)
            go(i, 20, x=500 * i - 250)
    elif task == "airpods":
        pick(1, *find(5, 0, 11), 8, 17, 8)
        go(1, 19, z=126)
        go(1, 24, a=0, b=pi / 2)
        place(1, 80, 0, 55, 17)
        go(1, 18, x=245)
        go(0, 27, x=80, y=58, f=10)
        go(0, 16, z=88)
        go(0, 20, y=-8)
        go(0, 18, z=55)
        go(0, 16, z=153)
