"""Render PNG previews of the standing assembly from build/preview/*.stl (headless, EGL).

Run: PYOPENGL_PLATFORM=egl uvx --with pyrender --with trimesh python render_preview.py
"""

import os

import numpy as np
import pyrender
import trimesh
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.join(HERE, "build", "preview")
PARTS = {  # name: RGB colour
    "panel": (0.12, 0.12, 0.12),
    "magnets": (0.7, 0.7, 0.72),
    "matrixportal": (0.1, 0.4, 0.25),
    "sht40": (0.2, 0.3, 0.8),
    "frame": (0.85, 0.5, 0.15),
}
# name: camera direction (from target towards camera, world coords: Y up, Z = rear), zoom target
VIEWS = {
    "front": ((0.0, 0.15, -1.0), None),
    "front_3-4": ((-0.6, 0.3, -1.0), None),
    "rear_3-4": ((-0.7, 0.4, 1.0), None),
    "side_standing": ((-1.0, 0.0, 0.0), None),
    "board_end_rear": ((-0.8, 0.5, 1.0), (-110.0, 0.0, 5.0)),
    "sensor_chamber_rear": ((0.0, -0.5, 1.0), (-58.0, -60.0, 8.0)),
    "seam_top_rear": ((0.5, 0.6, 1.0), (0.0, 62.0, 4.0)),
}


def look_at(eye, target, up=(0, 1, 0)):
    f = np.asarray(target, float) - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, u, -f, eye
    return m


def main():
    meshes = {}
    for f in sorted(os.listdir(PREV)):
        name = f[:-4]
        if f.endswith(".stl"):
            meshes[name] = (trimesh.load(os.path.join(PREV, f)), PARTS[name.split("_")[0]])
    lo = np.min([m.bounds[0] for m, _ in meshes.values()], axis=0)
    hi = np.max([m.bounds[1] for m, _ in meshes.values()], axis=0)
    centre, radius = (lo + hi) / 2, np.linalg.norm(hi - lo) / 2
    renderer = pyrender.OffscreenRenderer(1400, 900)
    for view, (direction, target) in VIEWS.items():
        scene = pyrender.Scene(bg_color=(1, 1, 1, 1), ambient_light=(0.35, 0.35, 0.35))
        for m, colour in meshes.values():
            mat = pyrender.MetallicRoughnessMaterial(baseColorFactor=(*colour, 1.0), roughnessFactor=0.7)
            scene.add(pyrender.Mesh.from_trimesh(m, material=mat, smooth=False))
        d = np.asarray(direction, float)
        d /= np.linalg.norm(d)
        tgt = centre if target is None else np.asarray(target, float)
        dist = radius * 3.1 if target is None else radius * 0.9
        pose = look_at(tgt + d * dist, tgt)
        scene.add(pyrender.PerspectiveCamera(yfov=np.radians(30)), pose=pose)
        scene.add(pyrender.DirectionalLight(intensity=3.0), pose=pose)
        scene.add(pyrender.DirectionalLight(intensity=2.0), pose=look_at(tgt + np.array([0.5, 1, 0.3]) * dist, tgt))
        color, depth = renderer.render(scene)
        color = color.copy()
        color[depth == 0] = 255  # white background
        Image.fromarray(color).save(os.path.join(PREV, view + ".png"))
    renderer.delete()


main()
