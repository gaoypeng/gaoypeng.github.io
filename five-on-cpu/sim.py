"""CPU simulation. Policy receives only a snapshot callback and a joint command sink."""

from itertools import product
from pathlib import Path

import cv2
import mujoco as mj
import numpy as np

from scene import GOALS, HOME, scene

cv2.setNumThreads(1)
CORNERS = np.array(list(product([-1.0, 1.0], repeat=3)))
UNIT = np.array([0.001, 0.001, 0.001, 1, 1, 1, 0.001, 0.001])


def joints(cmd):
    return np.array([list(q) + [q[-1]] for q in cmd]) * UNIT


class Trial:
    def __init__(self, task, seed, stress=False, record=False, blind=False):
        self.task, self.seed, self.record, self.blind = task, seed, record, blind
        self.xml = scene(task, seed, stress)
        m = self.m = mj.MjModel.from_xml_string(self.xml)
        d = self.d = mj.MjData(m)
        self.cmd = joints(HOME)
        d.qpos[:16] = d.ctrl[:] = self.cmd.ravel()
        if task == "airpods":
            d.joint("hinge").qpos[0] = 1.585
        mj.mj_forward(m, d)
        self.rng = np.random.default_rng(seed + 87181)
        self.events = []
        if task == "tracking":
            for i in range(4):
                t = round((0.4 + 4.6 * i + self.rng.uniform(0, 0.75)) * 50)
                self.events.append(
                    (t, self.rng.uniform(-0.055, 0.055), self.rng.uniform(0.205, 0.249))
                )
        self.cam = np.zeros(2)
        if stress:
            self.cam = self.rng.uniform(-4, 4, 2)
            m.geom_friction[:, 0] *= self.rng.uniform(0.6, 1.1)
        self.light = (
            self.rng.uniform(0.9, 1.08, 3)
            if stress
            else self.rng.uniform(0.97, 1.03, 3)
        )
        self.corners = CORNERS[None, :, :] * m.geom_size[:, None, :]
        self.colors = (
            np.clip(np.rint(m.geom_rgba[:, :3] * 255 * self.light), 0, 255)
            .astype(int)
            .tolist()
        )
        self.frames = []
        self.images = []
        self.reads = []
        self.image = None
        self.t = 0
        self.maxz = {}
        self.turn = False
        self.held = False
        self.seated = False
        self.lid = False
        self.returns = []
        self.maxshift = 0
        self.checks = []
        self.objs = {
            "jepa": "JEPA",
            "tracking": "JEPA",
            "marker": ["pen0", "pen1"],
            "cube": ["cube"],
            "airpods": ["bud"],
        }[task]
        self.ids = [m.body(n).id for n in self.objs]
        self.left = {m.body("jaw0" + str(i)).id for i in (0, 1)}
        self.right = {m.body("jaw1" + str(i)).id for i in (0, 1)}

    def rgb(self):
        """Flat-shaded orthographic raster, painter order by geom height, no semantic IDs."""
        d = self.d
        im = np.empty((400, 600, 3), np.uint8)
        im[:] = self.colors[0]
        pts = (
            self.corners @ d.geom_xmat.reshape(-1, 3, 3).transpose(0, 2, 1)
            + d.geom_xpos[:, None, :]
        )
        px = np.rint(
            (pts[:, :, :2] * [1000, -1000] + [300, 200] + self.cam) * 16
        ).astype("int32")
        for i in np.argsort(pts[:, :, 2].max(axis=1)):
            if i == 0:
                continue
            cv2.fillConvexPoly(im, cv2.convexHull(px[i]), self.colors[i], shift=4)
        return im

    def see(self):
        self.reads.append(self.t)
        if self.image is None or not self.blind:
            self.image = self.rgb()
        return self.image.copy()

    def send(self, q):
        d, m = self.d, self.m
        target = joints(q)
        for t, x, y in self.events:
            if self.t == t:
                d.xfrc_applied[self.ids[0], :2] = (x, y)
                self.maxshift = 0
                self.maxz["J"] = 0
            if self.t == t + 4:
                d.xfrc_applied[self.ids[0], :2] = 0
        # Linear interpolation between successive 50 Hz commands.
        delta = (target - self.cmd).ravel() / 5
        for _ in range(5):
            d.ctrl[:] += delta
            mj.mj_step(m, d, nstep=2)
        self.cmd = target
        self.t += 1
        if self.record:
            self.frames.append(d.qpos.copy())
            self.images.append(self.image)
        for name, b in zip(self.objs, self.ids):
            self.maxz[name] = max(self.maxz.get(name, 0), d.xpos[b, 2] * 1000)
        if self.task == "tracking":
            self.maxshift = max(
                self.maxshift, np.linalg.norm(d.xpos[self.ids[0], :2] * 1000 - GOALS[0])
            )
            for t, _, _ in self.events:
                if self.t == t + 188:
                    e, a, z = self.align()
                    self.returns.append((self.maxshift, self.maxz["J"], e, a, z))
        if self.task in ("cube", "airpods"):
            self.contacts()
        if self.t > 1600:
            raise TimeoutError

    def contacts(self):
        m, d = self.m, self.d
        if self.task == "cube":
            if d.xpos[self.ids[0], 2] < 0.1 or not 0.2 < d.joint("turn").qpos[0] < 1.35:
                return
            g = m.geom_bodyid[d.contact.geom]
            self.turn |= self.touches(g, self.left, self.ids[0]) and self.touches(
                g, self.right, m.body("layer").id
            )
        else:
            g = m.geom_bodyid[d.contact.geom]
            if d.xpos[self.ids[0], 2] > 0.06 and self.touches(
                g, self.right, self.ids[0]
            ):
                self.held = True
            if self.held and self.bud()[0]:
                self.seated = True
            if self.seated and self.touches(g, self.left, m.body("lid").id):
                self.lid = True

    @staticmethod
    def touches(g, arm, b):
        return any((i == b and j in arm) or (j == b and i in arm) for i, j in g)

    def align(self):
        d = self.d
        e = max(
            np.linalg.norm(d.xpos[b, :2] * 1000 - p) for b, p in zip(self.ids, GOALS)
        )
        a = max(
            np.degrees(
                np.arccos(np.clip((d.xmat[b].reshape(3, 3).trace() - 1) / 2, -1, 1))
            )
            for b in self.ids
        )
        z = max(abs(d.xpos[b, 2] * 1000 - 7) for b in self.ids)
        return e, a, z

    def bud(self):
        d = self.d
        b = self.ids[0]
        p = d.xpos[b] * 1000
        y = d.xmat[b].reshape(3, 3)[:, 1]
        e = np.linalg.norm(p[:2] - [80, 0])
        return bool(e < 5 and y[2] > 0.98 and 33 < p[2] < 37), e

    def score(self):
        d = self.d
        if self.task in ("jepa", "tracking"):
            e, a, z = self.align()
            lifted = min(self.maxz.values()) > 35
            if self.task == "tracking":
                lifted = len(self.returns) == 4 and all(
                    u > 40 and h > 35 and r < 5 and k < 5 and l < 1
                    for u, h, r, k, l in self.returns
                )
                if self.returns:
                    e = max(e, max(r[2] for r in self.returns))
                    a = max(a, max(r[3] for r in self.returns))
            return lifted and e < 5 and a < 5 and z < 1, e, a
        if self.task == "cube":
            p = d.xpos[self.ids[0]] * 1000
            e = np.linalg.norm(p[:2])
            a = abs(np.degrees(d.joint("turn").qpos[0]) - 90)
            return self.turn and e < 5 and abs(p[2] - 30) < 1 and a < 5, e, a
        if self.task == "marker":
            e = a = 0
            for i, b in enumerate(self.ids):
                p = d.xpos[b] * 1000
                y = d.xmat[b].reshape(3, 3)[:, 1]
                e = max(e, np.linalg.norm(p[:2] - [(-1) ** (i + 1) * 17, 40]))
                a = max(a, np.degrees(np.arccos(np.clip(y[2], -1, 1))))
                if not (
                    0 < p[2] - 67 * y[2] < 8
                    and p[2] + 67 * y[2] > 80
                    and np.max(abs(p[:2] - [0, 40])) < 30
                ):
                    return False, e, a
            return min(self.maxz.values()) > 120 and e < 8 and a < 8, e, a
        seat, e = self.bud()
        a = abs(np.degrees(d.joint("hinge").qpos[0]))
        return seat and self.lid and a < 4, e, a

    def run(self, policy):
        policy(self.task, self.see, self.send)
        for i in range(30):
            self.send(self.cmd[:, :7] / UNIT[:7])
            if i % 5 == 4:
                self.checks.append(self.score())
        ok = all(c[0] for c in self.checks) and not d_warnings(self.d)
        if self.record:
            Path("runs").mkdir(exist_ok=True)
            np.savez_compressed(
                "runs/" + self.task,
                xml=self.xml,
                seed=self.seed,
                qpos=self.frames,
                rgb=self.images,
            )
        return (
            bool(ok),
            float(max(c[1] for c in self.checks)),
            float(max(c[2] for c in self.checks)),
        )


def d_warnings(d):
    return np.any(d.warning.number) or not np.isfinite(d.qpos).all()
