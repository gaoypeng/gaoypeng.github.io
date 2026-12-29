"""Render synchronized, unlabelled views from saved 50 Hz MuJoCo trajectories.

Run python views.py -j 4. Each resulting .npy is a memory-mapped RGB
video. Each layer ends together at frame 325. The compositor adds a 30-frame hold.
"""

import argparse
import math
import os
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path
from xml.etree import ElementTree as ET

os.environ.setdefault("MUJOCO_GL", "egl")
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["LP_NUM_THREADS"] = "1"
os.environ.setdefault("MESA_SHADER_CACHE_DISABLE", "true")
import cv2
import mujoco as mj
import numpy as np

from sim import CORNERS

CAMERAS = {
    "jepa": ((0, 0.018, 0.044), 0.370, 90, -57),
    "cube": ((0, -0.008, 0.087), 0.313, 126, -35),
    "marker": ((0, 0.013, 0.086), 0.379, 99, -37),
    "airpods": ((0.015, 0.003, 0.068), 0.34, 73, -44),
    "tracking": ((-0.041, 0.021, 0.046), 0.381, 88, -54),
}
FRAMES = 356
MOTION = FRAMES - 30


def studio(xml, W, H):
    tree = ET.fromstring(xml)
    world = tree.find("worldbody")
    world.find("geom").set("rgba", "0 0 0 0")
    for light in world.findall("light"):
        world.remove(light)
    for direction, diffuse in [
        (".35 .52 -1", ".57 .55 .51"),
        ("-.8 -.5 -.1", ".24 .28 .33"),
    ]:
        ET.SubElement(
            world,
            "light",
            pos="0 0 1",
            dir=direction,
            directional="true",
            castshadow="false",
            diffuse=diffuse,
            specular=".18 .2 .22",
        )
    for i in range(2):
        tool = world.find(f".//body[@name='tool{i}']")
        if tool is None:
            continue
        # Cosmetic collars and screw heads on the same rigid tool; zero mass and no contact.
        for z, r, h, col in [
            (0.101, 0.0146, 0.002, ".13 .20 .27"),
            (0.104, 0.012, 0.0015, ".38 .5 .6"),
            (0.106, 0.007, 0.001, ".13 .20 .27"),
            (0.066, 0.015, 0.004, ".12 .19 .27"),
            (0.071, 0.0148, 0.001, ".14 .5 .84"),
        ]:
            ET.SubElement(
                tool,
                "geom",
                type="cylinder",
                pos=f"0 0 {z}",
                size=f"{r} {h}",
                rgba=col + " 1",
                mass="0",
                contype="0",
                conaffinity="0",
            )
        for x in (-0.044, -0.03, 0.03, 0.044):
            ET.SubElement(
                tool,
                "geom",
                type="cylinder",
                pos=f"{x} 0 .054",
                size=".0019 .0006",
                rgba=".6 .72 .78 1",
                mass="0",
                contype="0",
                conaffinity="0",
            )
    m = mj.MjModel.from_xml_string(ET.tostring(tree, encoding="unicode"))
    m.vis.global_.offwidth, m.vis.global_.offheight = W, H
    m.vis.global_.fovy = 25
    m.vis.quality.shadowsize = 256
    m.vis.quality.offsamples = 0
    m.vis.headlight.ambient[:] = (0.40, 0.42, 0.45)
    m.vis.headlight.diffuse[:] = (0.17, 0.17, 0.17)
    m.vis.headlight.specular[:] = 0.09
    return m


@lru_cache(None)
def paper(height, width):
    yy, xx = np.ogrid[-1 : 1 : complex(height), -1 : 1 : complex(width)]
    vignette = 5 * xx**2 + 4 * yy**2 + 2 * yy
    return np.uint8([244, 247, 250] - vignette[:, :, None])


def draw_view(renderer, data, cam):
    """Project visible geometry into a soft tabletop shadow for this camera."""
    renderer.update_scene(data, camera=cam)
    pixels = renderer.render()
    m = data.model
    eye = renderer.scene.camera
    pos = (eye[0].pos + eye[1].pos) * 0.5
    forward, up = eye[0].forward, eye[0].up
    # Reduced mattes. Each height band uses a different penumbra.
    mask = np.zeros((3, 133, 320), np.uint8)
    points = (
        CORNERS[None, :, :]
        * m.geom_size[:, None, :]
        @ data.geom_xmat.reshape(-1, 3, 3).transpose(0, 2, 1)
        + data.geom_xpos[:, None, :]
    )
    points[:, :, :2] += points[:, :, 2:] * [0.25, 0.26]
    points[:, :, 2] = 0
    centered = points - pos
    xy = (centered @ np.stack([np.cross(forward, up), -up], axis=1)) / (
        centered @ forward
    )[:, :, None]
    xy = np.rint(xy * 133 / (2 * math.tan(math.radians(12.5))) + [160, 66.5]).astype(
        "int32"
    )
    for j in range(1, len(xy)):
        if m.geom_contype[j] == 0:
            continue
        h = data.geom_xpos[j, 2]
        near = min(1.0, max(0.0, (0.045 - h) / 0.037))
        far = min(1.0, max(0.0, (h - 0.045) / 0.085))
        hull = cv2.convexHull(xy[j])
        for layer, weight in enumerate((66 * near, 42 * (1 - near - far), 26 * far)):
            if weight >= 1:
                cv2.fillConvexPoly(mask[layer], hull, round(weight))
    density = np.minimum(
        82,
        np.sum(
            [cv2.GaussianBlur(a, (0, 0), s) for a, s in zip(mask, [1, 3, 6.5])], axis=0
        ),
    ).astype("uint8")
    h, w = pixels.shape[:2]
    alpha = cv2.resize(density, (w, h))
    matte = cv2.inRange(pixels, (0, 0, 0), (0, 0, 0))
    backdrop = cv2.subtract(
        paper(h, w), cv2.merge([alpha, alpha, cv2.multiply(alpha, 0.75)])
    )
    cv2.copyTo(backdrop, matte, pixels)
    return pixels


def smooth(x):
    return 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, x)))


def frame_camera(cam, task, u):
    target, span, angle, elevation = CAMERAS[task]
    cam.elevation = elevation
    cam.lookat[:] = target
    cam.azimuth = angle + 7 * (smooth(u) - 0.5)
    span *= 1.015 - 0.03 * smooth(u)
    if task in ("jepa", "marker", "tracking"):
        close = (
            smooth((u - 0.81) / 0.19)
            if task == "jepa"
            else smooth((u - 0.74) / 0.26)
            if task != "tracking"
            else smooth((u - 0.88) / 0.12)
        )
        span *= 1 - (0.33 if task != "tracking" else 0.34) * close
        if task == "jepa":
            cam.lookat[1] -= 0.092 * close
        elif task == "tracking":
            cam.lookat[:2] += np.array([0.041, -0.104]) * close
        else:
            cam.lookat[2] -= 0.018 * close
            cam.lookat[1] += 0.028 * close
    elif task == "airpods":
        pan = smooth((u - 0.26) / 0.36)
        cam.lookat[:] = np.array(target) * (1 - pan) + np.array([0.08, 0, 0.065]) * pan
        span *= 1 - 0.245 * pan
    elif task == "cube":
        rise = smooth((u - 0.15) / 0.16) - smooth((u - 0.68) / 0.2)
        cam.lookat[2] += 0.026 * rise
        span *= 1 - 0.105 * rise
    cam.distance = span / (2 * math.tan(math.radians(12.5)))


def render(args):
    task, index, root, out = args
    name = f"{task}-{index}"
    width, height = (
        (1920, 800) if not index else (960, 400) if index < 4 else (480, 200)
    )
    with np.load(root / (name + ".npz")) as z:
        m = studio(str(z["xml"]), width, height)
        states = z["qpos"]
    d = mj.MjData(m)
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    tmp = out / (name + ".tmp")
    n = MOTION - (0 if not index else 76 if index < 4 else 150)
    velocity = np.empty(m.nv)
    layer = np.lib.format.open_memmap(
        tmp, mode="w+", dtype="uint8", shape=(n, height, width, 3)
    )
    with mj.Renderer(m, height, width) as r:
        for frame in range(n):
            u = frame / (n - 1)
            # Sample subframes on the joint manifold, including free-body rotations.
            step = u * (len(states) - 1)
            j = min(int(step), len(states) - 2)
            d.qpos[:] = states[j]
            mj.mj_differentiatePos(m, velocity, 1.0, states[j], states[j + 1])
            mj.mj_integratePos(m, d.qpos, velocity, step - j)
            mj.mj_forward(m, d)
            frame_camera(cam, task, u)
            layer[frame] = draw_view(r, d, cam)
    layer.flush()
    del layer
    tmp.replace(out / (name + ".npy"))
    return name


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("-j", type=int, default=2)
    p.add_argument("--tasks", nargs="+", choices=tuple(CAMERAS), default=list(CAMERAS))
    p.add_argument("--root", type=Path, default=Path("runs"))
    p.add_argument("--out", type=Path, default=Path("/tmp/mosaic60"))
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    jobs = [(t, i, args.root, args.out) for t in args.tasks for i in range(16)]
    with Pool(args.j) as pool:
        for layer in pool.imap_unordered(render, jobs):
            print(layer, flush=True)


if __name__ == "__main__":
    main()
