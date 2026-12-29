from math import cos, pi, sin

import cv2
import numpy as np


def play(task, see, send):
    # Per tool: XYZ mm, local Z/X/Y rotations (rad), half-aperture mm.
    q = np.array([[-275.0, -85, 165, 0, 0, 0, 40], [275.0, -85, 165, 0, 0, 0, 40]])
    t = 0

    def go(i, n, **kw):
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
        mask = cv2.inRange(
            cv2.cvtColor(im, cv2.COLOR_RGB2HSV), (0, 180, 150), (180, 255, 255)
        )
        blobs = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        if task == "cube":
            blobs = [cv2.findNonZero(mask)]
        for b in blobs:
            if task == "marker" and cv2.contourArea(b) < 200:
                continue
            (x, y), _, a = cv2.minAreaRect(b)
            a = ((45 - a) % 90 - 45) * pi / 180
            c, s = cos(a), sin(a)

            def ink(i, j):
                return mask[round(y - i * s - j * c), round(x + i * c - j * s)]

            if task == "tracking":
                if x > 210 and y > 244:
                    continue
                if y < 32:
                    h = ((b - [x, y]) @ [s, c]).max() - 27
                    x, y = x + h * s, y + h * c
            elif task == "jepa":
                label = (
                    0
                    if not ink(-17, 18)
                    else 3
                    if ink(17, -12)
                    else 1
                    if ink(0, -22)
                    else 2
                )
                if label != k:
                    continue
            elif task == "marker" and (x > 300) != bool(k):
                continue
            return x - 300 + u * c - v * s, 200 - y + u * s + v * c, a
        raise ValueError("object missing")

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
                go(0, 21)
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
            pick(i, *find(i, 0, 24), 8, 16, 6)
            go(i, 22, z=182)
            go(i, 27, a=0, b=pi / 2)
            go(i, 22, x=34 * i - 17, y=40)
            go(i, 20, z=98)
            go(i, 10, f=13)
            go(i, 19, z=199)
            go(i, 20, x=500 * i - 250)
    elif task == "airpods":
        pick(1, *find(5, 0, 11), 8, 17, 8)
        go(1, 22, z=162)
        go(1, 24, a=0, b=pi / 2)
        place(1, 80, 0, 55, 17)
        go(1, 18, x=245)
        go(0, 27, x=80, y=58, f=10)
        go(0, 16, z=88)
        go(0, 20, y=-8)
        go(0, 18, z=55)
        go(0, 16, z=153)
