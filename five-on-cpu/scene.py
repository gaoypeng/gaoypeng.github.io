"""Parametric MuJoCo test fixtures. Lengths in mm until XML serialization."""

import colorsys
import numpy as np

TASKS = ["jepa", "tracking", "cube", "marker", "airpods"]
COLORS = [(37, 107, 230), (30, 176, 106), (224, 48, 74), (248, 183, 28)]
INK = (27, 39, 58)
METAL = (112, 140, 157)
WHITE = (246, 246, 246)
TEAL = (56, 158, 165)
GOALS = [(-135 + 90 * i, -95) for i in range(4)]
HOME = [[-275, -85, 165, 0, 0, 0, 40], [275, -85, 165, 0, 0, 0, 40]]


def nums(v):
    return " ".join(f"{a:.9g}" for a in v)


def xyz(v):
    return nums(a * 0.001 for a in v)


def geom(p, s, color, extra="", kind="box", mass=0.004):
    return (
        f'<geom type="{kind}" pos="{xyz(p)}" size="{xyz(s)}" mass="{mass}" '
        f'rgba="{nums(a / 255 for a in color)} 1" {extra}/>'
    )


def free(name, x, y, z, a):
    return f'<body name="{name}" pos="{xyz((x, y, z))}" euler="0 0 {a}"><freejoint/>'


decor = 'contype="0" conaffinity="0" group="2"'


def robot(i):
    # Actuated Cartesian stages and two independent jaws. Tips close on local X.
    s = f'<body name="tool{i}" gravcomp="1">'
    acts = ""
    for j, axis in enumerate(["1 0 0", "0 1 0", "0 0 1", "0 0 1", "1 0 0", "0 1 0"]):
        k = "hinge" if j >= 3 else "slide"
        s += f'<joint name="q{i}{j}" type="{k}" axis="{axis}" armature="{0.002 if j >= 3 else 0.3}"/>'
        kp, kv = (180, 1.4) if j >= 3 else (9000, 135)
        acts += f'<position joint="q{i}{j}" kp="{kp}" kv="{kv}"/>'
    s += geom((0, 0, 43), (51, 12, 11), INK, mass=0.14)
    s += geom((0, 0, 56), (22, 13, 3), TEAL, decor, mass=0)
    s += geom((0, 0, 80), (14, 23), METAL, decor, "cylinder", 0)
    for j, d in enumerate([-1, 1]):
        s += f'<body name="jaw{i}{j}" gravcomp="1"><joint name="f{i}{j}" type="slide" axis="{d} 0 0"/>'
        s += geom(
            (d * 3, 0, 15),
            (3, 5, 20),
            METAL,
            'friction="1.6 .003 .0001" condim="4"',
            mass=0.031,
        )
        s += geom((d * 3, 0, 1), (3.1, 5.1, 6.2), INK, decor, mass=0)
        s += "</body>"
        acts += f'<position joint="f{i}{j}" kp="2400" kv="15" forcerange="-7 7"/>'
    return s + "</body>", acts


def paints(rng, n):
    # Separate hue bands, fresh saturation and brightness for every object.
    hues = (rng.random() + (rng.permutation(n) + rng.uniform(-0.16, 0.16, n)) / n) % 1
    return [
        tuple(
            round(255 * c)
            for c in colorsys.hsv_to_rgb(
                h, rng.uniform(0.81, 0.96), rng.uniform(0.78, 0.97)
            )
        )
        for h in hues
    ]


def letters(rng, track, scale):
    colors = paints(rng, 4)
    s = ""
    # Bounding box 44 x 54. Stroke blocks are the contact surfaces.
    shapes = [
        [(17, 0, 5, 27), (-5, -22, 17, 5), (-17, -12, 5, 5)],
        [(-17, 0, 5, 27), (5, 22, 17, 5), (5, 0, 17, 4), (5, -22, 17, 5)],
        [(-17, 0, 5, 27), (5, 22, 17, 5), (5, 0, 17, 4), (17, 10.5, 5, 6.5)],
        [(-17, 0, 5, 27), (17, 0, 5, 27), (0, 22, 12, 5), (0, 0, 12, 4)],
    ]
    order = rng.permutation(4)
    for i, (name, parts) in enumerate(zip("JEPA", shapes)):
        x, y = GOALS[i]
        a = 0
        if not track:
            x = (order[i] - 1.5) * 113 + rng.uniform(-16, 16) * scale
            y = 65 + rng.uniform(-55, 55) * scale
            a = rng.uniform(-0.36, 0.36) * scale
        s += free(name, x, y, 7.05, a)
        for u, v, w, h in parts:
            s += geom((u, v, 0), (w, h, 7), colors[i], mass=w * h * 0.00005)
        s += "</body>"
    return s


def cube(x, y, a, colors):
    s = free("cube", x, y, 30.05, a)
    for layer in range(2):
        if layer:
            s += '<body name="layer"><joint name="turn" axis="1 0 0" damping=".0006" frictionloss=".001"/>'
        s += geom(
            (20 if layer else -10, 0, 0),
            (9.95 if layer else 19.95, 30, 30),
            INK,
            mass=0.025 if layer else 0.050,
        )
        for k in range(3):
            for side in (-1, 1):
                for u in (-20, 0, 20):
                    for v in (-20, 0, 20):
                        p = [u, v]
                        p.insert(k, side * 30.1)
                        if (p[0] > 5) != bool(layer):
                            continue
                        size = [9, 9]
                        size.insert(k, 0.2)
                        s += geom(
                            p,
                            size,
                            colors[2 * k + (side > 0)],
                            decor,
                            mass=0,
                        )
    return s + "</body></body>"


def marker(rng, scale):
    s = ""
    colors = paints(rng, 2)
    if rng.random() < 0.4:
        colors = [COLORS[0], COLORS[2]][:: rng.choice([-1, 1])]
    for i, x in enumerate([-143, 143]):
        u = rng.uniform(-22, 22) * scale
        v = rng.uniform(-51, 68) * scale
        a = rng.uniform(-0.44, 0.44) * scale
        s += free("pen" + str(i), x + u, v, 8.05, a)
        s += geom((0, 0, 0), (8, 67, 8), colors[i], mass=0.025)
        for w in (-53, 53):
            s += geom((0, w, 0), (8.1, 2, 8.1), WHITE, decor, mass=0)
        s += "</body>"
    # Fixed square cup with physical bottom and four walls.
    s += geom((0, 40, 2), (42, 42, 2), TEAL)
    for d in (-1, 1):
        s += geom((40 * d, 40, 40), (2, 42, 40), TEAL)
        s += geom((0, 40 + 40 * d, 40), (38, 2, 40), TEAL)
    return s


def ear(x, y, a, color):
    # T-shaped earbud lying on its back; body frame origin at the head.
    s = free("bud", x, y, 8.05, a)
    s += geom((0, 0, 0), (10, 9, 8), color, mass=0.008)
    s += geom((0, -20, 0), (4, 11, 8), color, mass=0.004)
    s += '</body><body name="case" pos=".08 0 0">'
    s += geom((0, 0, 2), (33, 25, 2), METAL)
    for d in (-1, 1):
        s += geom((d * 24, 0, 24), (9, 25, 22), TEAL)
        s += geom((0, d * 20, 24), (15, 5, 22), TEAL)
    s += '<body name="lid" pos="0 .025 .046"><joint name="hinge" axis="-1 0 0" damping=".0006" range="0 1.59"/>'
    s += geom((0, -25, 2), (33, 25, 2), METAL, mass=0.023)
    return s + "</body></body>"


def scene(task, seed, stress=False):
    rng = np.random.default_rng(seed)
    scale = 1.5 if stress else 1
    s = """<mujoco><compiler angle="radian"/>
    <option timestep=".002" integrator="implicitfast" cone="elliptic" impratio="20" iterations="15"/>
    <visual><global offwidth="1600" offheight="1000"/><quality shadowsize="1536" offsamples="2"/>
    <headlight ambient=".42 .42 .42" diffuse=".46 .46 .46" specular=".14 .14 .14"/></visual>
    <default><geom solref=".004 1" solimp=".94 .99 .001" friction=".65 .002 .0001"/></default>
    <worldbody><light pos="-.3 -.3 .8" dir=".4 .4 -1" diffuse=".55 .55 .55" directional="true"/>
    """
    s += geom((0, 0, -16), (800, 650, 16), (191, 204, 215))
    acts = ""
    for i in (0, 1):
        b, c = robot(i)
        s += b
        acts += c
    if task in ("jepa", "tracking"):
        s += letters(rng, task == "tracking", scale)
    elif task == "marker":
        s += marker(rng, scale)
    elif task == "cube":
        s += cube(
            *rng.uniform(-48, 48, 2) * scale,
            rng.uniform(-0.34, 0.34) * scale,
            paints(rng, 6),
        )
    elif task == "airpods":
        x = rng.uniform(-164, -26) if rng.random() < 0.65 else rng.uniform(175, 201)
        y = rng.uniform(-60, 69) * scale
        s += ear(x, y, rng.uniform(-0.4, 0.4) * scale, paints(rng, 1)[0])
    else:
        raise ValueError(task)
    return s + "</worldbody><actuator>" + acts + "</actuator></mujoco>"
