#!/usr/bin/env python3
"""Paints the animals that wander through the meadow into
public/paint/animals-{light,dark}.webp.

Each animal is first blocked in as flat shapes, then painted over with short
thick brush strokes that take their colour from the shape under them, and
lit from the upper left like the rest of the page. One row of cells: body,
head and leg for the sheep, then the same for the cow.

Drawn from a fixed seed. Needs numpy and Pillow.

  python3 scripts/paint-animals.py
"""
import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "public" / "paint"
spec = importlib.util.spec_from_file_location("paper", HERE / "paint-paper.py")
paper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paper)

W, H = 160, 160
SEED = 20261128

# Each animal is painted in three parts, so it can walk: a body, a head that
# turns on the neck, and one leg that is drawn four times. Parts face right.


def sheep_body(d):
    wool, shade = "#efe6d3", "#d3c6ab"
    d.ellipse([14, 42, 146, 122], fill=wool)
    d.ellipse([20, 82, 140, 124], fill=shade)
    d.ellipse([24, 38, 136, 108], fill=wool)
    d.ellipse([4, 58, 30, 86], fill=wool)


def sheep_head(d):
    wool, dark = "#efe6d3", "#3b332d"
    d.ellipse([52, 52, 116, 108], fill=dark)
    d.ellipse([40, 44, 66, 62], fill=dark)
    d.ellipse([44, 30, 96, 66], fill=wool)


def sheep_leg(d):
    d.rounded_rectangle([70, 18, 90, 150], radius=8, fill="#3b332d")


def cow_body(d):
    hide, shade, patch, dark, pink = "#eee7da", "#d2c8b6", "#7b4a2d", "#3a2a20", "#d9a79a"
    d.line([16, 54, 8, 108], fill=hide, width=6)
    d.ellipse([2, 102, 15, 122], fill=dark)
    d.rounded_rectangle([10, 40, 150, 114], radius=32, fill=hide)
    d.ellipse([20, 86, 142, 118], fill=shade)
    d.ellipse([84, 104, 116, 126], fill=pink)
    d.ellipse([24, 36, 80, 90], fill=patch)
    d.ellipse([96, 52, 138, 100], fill=patch)
    d.ellipse([62, 70, 92, 96], fill=patch)


def cow_head(d):
    hide, patch = "#eee7da", "#7b4a2d"
    d.rounded_rectangle([48, 44, 112, 108], radius=20, fill=patch)
    d.ellipse([84, 76, 126, 114], fill=hide)
    d.ellipse([36, 40, 60, 58], fill=patch)
    d.polygon([(66, 46), (72, 24), (80, 46)], fill="#e8dcc0")


def cow_leg(d):
    d.rounded_rectangle([70, 18, 90, 140], radius=8, fill="#eee7da")
    d.rounded_rectangle([70, 136, 90, 150], radius=4, fill="#3a2a20")


def paint(rng, block):
    """Lay strokes over the blocked-in shapes; returns colour, alpha."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    block(ImageDraw.Draw(img))
    target = np.asarray(img).astype(float) / 255
    inside = target[..., 3] > 0.5
    pts = np.argwhere(inside)
    colour = np.zeros((H, W, 3))
    alpha = np.zeros((H, W))
    height = np.zeros((H, W))
    for count, (l0, l1), (w0, w1) in ((200, (22, 38), (10, 16)), (700, (9, 17), (5, 8))):
        for _ in range(count):
            cy, cx = pts[rng.integers(len(pts))]
            c = target[cy, cx, :3] * rng.uniform(0.9, 1.08) + rng.normal(0, 0.012, 3)
            ang = rng.normal(0.2, 0.55)
            ys, xs, sh, cover = paper.stroke(
                rng, cx, cy, ang, rng.uniform(l0, l1), rng.uniform(w0, w1), rng.normal(0, 0.004)
            )
            ky, kx = (ys >= 0) & (ys < H), (xs >= 0) & (xs < W)
            win = np.ix_(ys[ky], xs[kx])
            cover = cover[np.ix_(ky, kx)]
            sh = sh[np.ix_(ky, kx)]
            colour[win] = colour[win] * (1 - cover[..., None]) + c * cover[..., None]
            height[win] = height[win] * (1 - cover) + (sh + rng.uniform(-0.1, 0.1)) * cover
            alpha[win] = np.maximum(alpha[win], cover)
    # Keep the paint close to the shape, so legs and heads stay readable
    near = np.asarray(img.getchannel("A").filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.5))) / 255
    alpha = np.clip(alpha * near, 0, 1)
    shade = paper.relief(height)
    shade = np.tanh(shade / (2.2 * shade.std())) * 0.3
    lit = np.clip(colour * (1 + shade[..., None]) + np.maximum(shade, 0)[..., None] * 0.12, 0, 1)
    return lit, alpha


def main():
    rng = np.random.default_rng(SEED)
    cells = [
        paint(rng, block)
        for block in (sheep_body, sheep_head, sheep_leg, cow_body, cow_head, cow_leg)
    ]
    rgb = np.concatenate([c for c, _ in cells], axis=1)
    a = np.concatenate([a for _, a in cells], axis=1)
    for name, tint in (("light", None), ("dark", np.array([0.5, 0.52, 0.66]))):
        out = rgb if tint is None else rgb * tint
        sheet = np.dstack([out, a])
        Image.fromarray(np.round(sheet * 255).astype(np.uint8), "RGBA").save(
            OUT / f"animals-{name}.webp", quality=92, method=6
        )


if __name__ == "__main__":
    main()
