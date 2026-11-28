"""Render registered models to build/render/<name>.png and print their measurements.

One sheet per model: top, front, right and isometric views at a shared scale, shaded, with creases
and outlines drawn, plus a 10 mm bar and the bounding box and volume. It exists so a person or a
vision model can check a shape in seconds without opening the slicer. A picture and a bounding box
show that the shape is the one intended; they do not show that it fits or prints.

    uv run python render.py            every model
    uv run python render.py clip snail only these
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from models import MODELS

OUT = Path(__file__).parent / "build" / "render"
TILE, SS, MARGIN = 480, 2, 36  # tile size in pixels, supersampling factor, tile margin
BACKGROUND, BODY, LINE = (247, 247, 245), np.array([150, 185, 215.0]), np.array([25, 30, 40.0])
LIGHT = np.array([-0.35, 0.5, 0.8]) / np.linalg.norm([-0.35, 0.5, 0.8])  # in view space
# One hue, light to dark, for a quantity drawn on the surface: 0 is the lightest, 1 the darkest.
RAMP = np.array([(205, 226, 251), (134, 182, 239), (57, 135, 229), (28, 92, 171), (13, 54, 107.0)])
FOOTER = 46
ISO = np.array([1.0, -1.0, 1.0]) / np.sqrt(3)

# name -> (direction from the part toward the viewer, up on screen, caption)
VIEWS = {
    "top": ((0, 0, 1), (0, 1, 0), "top: X right, Y up"),
    "iso": (ISO, (0, 0, 1), "iso: seen from +X -Y +Z"),
    "front": ((0, -1, 0), (0, 0, 1), "front: X right, Z up"),
    "right": ((1, 0, 0), (0, 0, 1), "right: Y right, Z up"),
}


def view_matrix(toward, up) -> np.ndarray:
    """Rows are screen right, screen up and toward-the-viewer, in model coordinates."""
    w = np.asarray(toward, float)
    w /= np.linalg.norm(w)
    u = np.asarray(up, float)
    u = u - (u @ w) * w
    u /= np.linalg.norm(u)
    return np.array([np.cross(u, w), u, w])


def mesh(part, tolerance: float = 0.02) -> tuple[np.ndarray, np.ndarray]:
    vertices, triangles = part.tessellate(tolerance, 0.2)
    return np.array([(v.X, v.Y, v.Z) for v in vertices]), np.array(triangles, int)


def ramp(t: np.ndarray) -> np.ndarray:
    """Colours for numbers in 0..1."""
    stops = np.linspace(0, 1, len(RAMP))
    return np.stack([np.interp(np.clip(t, 0, 1), stops, RAMP[:, c]) for c in range(3)], axis=-1)


def rasterize(points: np.ndarray, triangles: np.ndarray, size: int, values=None):
    """Z-buffer the triangles. points are in pixels: x right, y down, z toward the viewer.

    values, one number per point, are blended across each triangle into the third result.
    """
    depth = np.full((size, size), -np.inf)
    normal = np.zeros((size, size, 3))
    blend = np.zeros((size, size))
    a, b, c = (points[triangles[:, i]] for i in range(3))
    n = np.cross(b - a, c - a)
    area = n[:, 2].copy()  # twice the signed screen area
    length = np.linalg.norm(n, axis=1)
    keep = (np.abs(area) > 1e-9) & (length > 0)
    n[keep] /= length[keep, None]
    n[n[:, 2] < 0] *= -1  # shade whichever side faces the viewer
    lo = np.floor(np.minimum(np.minimum(a, b), c)[:, :2]).astype(int).clip(0, size - 1)
    hi = np.ceil(np.maximum(np.maximum(a, b), c)[:, :2]).astype(int).clip(0, size - 1)
    for i in np.flatnonzero(keep):
        (x0, y0), (x1, y1) = lo[i], hi[i]
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        wa = ((c[i, 0] - b[i, 0]) * (ys - b[i, 1]) - (c[i, 1] - b[i, 1]) * (xs - b[i, 0])) / area[i]
        wb = ((a[i, 0] - c[i, 0]) * (ys - c[i, 1]) - (a[i, 1] - c[i, 1]) * (xs - c[i, 0])) / area[i]
        wc = 1 - wa - wb
        z = wa * a[i, 2] + wb * b[i, 2] + wc * c[i, 2]
        window = depth[y0 : y1 + 1, x0 : x1 + 1]
        hit = (wa >= -1e-6) & (wb >= -1e-6) & (wc >= -1e-6) & (z > window)
        window[hit] = z[hit]
        normal[y0 : y1 + 1, x0 : x1 + 1][hit] = n[i]
        if values is not None:
            va, vb, vc = values[triangles[i]]
            blend[y0 : y1 + 1, x0 : x1 + 1][hit] = (wa * va + wb * vb + wc * vc)[hit]
    return depth, normal, blend


def outlines(depth: np.ndarray, normal: np.ndarray) -> np.ndarray:
    """Pixels on a silhouette, a crease, or a step in depth that the surface slope cannot explain."""
    solid = np.isfinite(depth)
    z = np.where(solid, depth, 0.0)
    nz = normal[..., 2].clip(0.05, 1)
    slope = np.sqrt(1 - nz**2) / nz
    marked = np.zeros_like(solid)
    for axis in (0, 1):
        first = [slice(None)] * 2
        second = [slice(None)] * 2
        first[axis], second[axis] = slice(None, -1), slice(1, None)
        p, q = tuple(first), tuple(second)
        both = solid[p] & solid[q]
        crease = (normal[p] * normal[q]).sum(-1) < 0.82
        step = np.abs(z[p] - z[q]) > 2 + 3 * np.maximum(slope[p], slope[q])
        edge = (solid[p] != solid[q]) | (both & (crease | step))
        marked[p] |= edge
        marked[q] |= edge
    return marked


def tile(points, triangles, view, scale: float, values=None, mark=None) -> Image.Image:
    """One view. values (0..1 per point) colour the surface with RAMP; mark is a point to ring."""
    size = TILE * SS
    cam = points @ view_matrix(*view[:2]).T
    centre = (cam[:, :2].min(0) + cam[:, :2].max(0)) / 2
    px = np.empty_like(cam)
    px[:, 0] = size / 2 + (cam[:, 0] - centre[0]) * scale * SS
    px[:, 1] = size / 2 - (cam[:, 1] - centre[1]) * scale * SS
    px[:, 2] = cam[:, 2] * scale * SS
    depth, normal, blend = rasterize(px, triangles, size, values)
    lit = (normal @ LIGHT).clip(0, 1)[..., None]
    # Coloured surfaces are lit only faintly, so that shading is not read as a value.
    body = (0.3 + 0.7 * lit) * BODY if values is None else (0.85 + 0.15 * lit) * ramp(blend)
    rgb = np.where(np.isfinite(depth)[..., None], body, BACKGROUND)
    rgb[outlines(depth, normal)] = LINE
    image = Image.fromarray(rgb.astype(np.uint8)).resize((TILE, TILE), Image.Resampling.LANCZOS)
    if mark is not None:
        m = np.asarray(mark, float) @ view_matrix(*view[:2]).T
        x, y = TILE / 2 + (m[0] - centre[0]) * scale, TILE / 2 - (m[1] - centre[1]) * scale
        ImageDraw.Draw(image).ellipse([x - 9, y - 9, x + 9, y + 9], outline=tuple(LINE.astype(int)), width=2)
    return image


def measurements(part) -> str:
    box = part.bounding_box()
    size, low = box.size, box.min
    return (
        f"box {size.X:.2f} x {size.Y:.2f} x {size.Z:.2f} mm, "
        f"min ({low.X:.2f}, {low.Y:.2f}, {low.Z:.2f}), volume {part.volume:.1f} mm3, "
        f"{len(part.solids())} solid, {'valid' if part.is_valid else 'INVALID'}"
    )


def sheet(points, triangles, caption: str, values=None, mark=None, extra: int = 0) -> Image.Image:
    """The four views at one scale, a 10 mm bar and a caption, with `extra` blank pixels below."""
    # One scale for all four views, from the largest extent any of them shows.
    extent = max(np.ptp(points @ view_matrix(*v[:2]).T[:2].T, axis=0).max() for v in VIEWS.values())
    scale = (TILE - 2 * MARGIN) / extent
    font = ImageFont.load_default(size=15)
    page = Image.new("RGB", (2 * TILE, 2 * TILE + FOOTER + extra), BACKGROUND)
    draw = ImageDraw.Draw(page)
    for i, view in enumerate(VIEWS.values()):
        x, y = (i % 2) * TILE, (i // 2) * TILE
        page.paste(tile(points, triangles, view, scale, values, mark), (x, y))
        draw.text((x + 10, y + 8), view[2], fill=(60, 60, 60), font=font)
    bar_y = 2 * TILE + FOOTER / 2
    draw.line([(12, bar_y), (12 + 10 * scale, bar_y)], fill=(25, 30, 40), width=3)
    draw.text((22 + 10 * scale, bar_y - 9), f"10 mm    {caption}", fill=(60, 60, 60), font=font)
    return page


def render(name: str, out: Path = OUT) -> tuple[Path, str]:
    part = MODELS[name]()
    summary = measurements(part)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{name}.png"
    sheet(*mesh(part), f"{name}: {summary}").save(path)
    return path, summary


if __name__ == "__main__":
    names = sys.argv[1:] or list(MODELS)
    unknown = [n for n in names if n not in MODELS]
    if unknown:
        sys.exit(f"unknown model {', '.join(unknown)}; known: {', '.join(MODELS)}")
    for name in names:
        path, summary = render(name)
        print(f"{path.relative_to(OUT.parent.parent)}  {summary}")
