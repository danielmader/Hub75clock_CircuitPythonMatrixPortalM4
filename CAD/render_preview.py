"""Render PNG previews of the assembly from build/preview/*.stl.

Run: uvx --with numpy-stl --with matplotlib python render_preview.py
"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from stl import mesh

HERE = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.join(HERE, "build", "preview")
PARTS = {  # name: colour
    "panel": "#303030",
    "magnets": "#b0b0b0",
    "matrixportal": "#1f5f3f",
    "sht40": "#3050c0",
    "cap": "#e08020",
    "feet": "#4090d0",
}
VIEWS = {  # name: (elev, azim, xlim or None); azim 90 looks at the LED face
    "front": (5, 90, None),
    "rear": (5, -90, None),
    "rear_3-4": (20, -130, None),
    "side_standing": (0, 180, None),
    "cap_rear_closeup": (30, -120, (-160, -30)),
    "cap_front_closeup": (10, 120, (-160, -30)),
}


def shade(vectors, colour):
    n = np.cross(vectors[:, 1] - vectors[:, 0], vectors[:, 2] - vectors[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    light = np.array([0.3, 0.8, -0.5])
    light /= np.linalg.norm(light)
    k = 0.45 + 0.55 * np.abs(n @ light)
    base = np.array(matplotlib.colors.to_rgb(colour))
    return np.clip(base[None, :] * k[:, None], 0, 1)


def main():
    meshes = {n: mesh.Mesh.from_file(os.path.join(PREV, n + ".stl")) for n in PARTS}
    for view, (elev, azim, xlim) in VIEWS.items():
        fig = plt.figure(figsize=(12, 8), dpi=100)
        ax = fig.add_subplot(projection="3d")
        faces, colours = [], []
        for name, m in meshes.items():
            # plot axes (x, -z, y): world Y up, rotation only (no mirror)
            v = np.stack([m.vectors[:, :, 0], -m.vectors[:, :, 2], m.vectors[:, :, 1]], axis=2)
            faces.append(v)
            colours.append(shade(v, PARTS[name]))
        # one collection, so matplotlib depth-sorts the faces of all parts together
        faces, colours = np.vstack(faces), np.vstack(colours)
        ax.add_collection3d(Poly3DCollection(faces, facecolors=colours, linewidths=0))
        pts = faces.reshape(-1, 3)
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        if xlim:
            lo[0], hi[0] = xlim
            lo[2], hi[2] = -100, 75
        c, r = (lo + hi) / 2, (hi - lo).max() / 2
        ax.set_xlim(c[0] - r, c[0] + r)
        ax.set_ylim(c[1] - r, c[1] + r)
        ax.set_zlim(c[2] - r, c[2] + r)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        ax.set_title(view)
        fig.savefig(os.path.join(PREV, view + ".png"), bbox_inches="tight")
        plt.close(fig)


main()
