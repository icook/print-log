"""Shared drafting helpers for build123d 0.13: orthographic views, named dimensions, a layered sheet.

A model's drawing script supplies a solid, a list of `Dim` (named, two model-space points, where the
dimension line goes) and its own notes. Everything here is model-agnostic. The dimension VALUE is the
distance between the two projected points, so it follows the model; only `Dim.tag` ("A" assumed tool
dimension, "M" measured on the pegboard) is a judgement typed by the author.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from build123d import (Compound, Draft, Edge, ExportDXF, ExportSVG, ExtensionLine, LineType, Plane, Pos, Vector,
                       Wire, DimensionLine)

FONT = "Liberation Sans"
PAGE = (297.0, 210.0)  # A4 landscape, sheet origin at the page centre

# layer -> (svg weight, svg/dxf line type, filled?, rgb)
LAYERS = {
    "visible": (0.35, LineType.CONTINUOUS, False, (0.0, 0.0, 0.0)),
    "hidden": (0.18, LineType.HIDDEN, False, (0.35, 0.35, 0.35)),
    "thin": (0.13, LineType.CONTINUOUS, False, (0.0, 0.0, 0.0)),
    "center": (0.13, LineType.CENTER, False, (0, 0.43, 0)),
    "dims": (0.09, LineType.CONTINUOUS, True, (0.0, 0.0, 0.0)),
    "text": (0.05, LineType.CONTINUOUS, True, (0.0, 0.0, 0.0)),
    "frame": (0.09, LineType.CONTINUOUS, True, (0, 0, 0.63)),
    "note": (0.25, LineType.CONTINUOUS, False, (0.7, 0, 0)),
}


def text(s: str, size: float, at: tuple[float, float], align: str = "l") -> Compound:
    """Filled glyph outlines; align l/c/r on x, vertically centred on `at`."""
    from build123d import Align
    ax = {"l": Align.MIN, "c": Align.CENTER, "r": Align.MAX}[align]
    t = Compound.make_text(s, size, font=FONT, align=(ax, Align.CENTER))
    return Pos(at[0], at[1], 0) * t


def draft(size: float = 2.4) -> Draft:
    return Draft(font_size=size, font=FONT, arrow_length=2.2, line_width=0.12, decimal_precision=1,
                 display_units=False, extension_gap=1.0, pad_around_text=1.0)


@dataclass(frozen=True)
class View:
    """An orthographic view: where the camera is, which model axes become paper u and v, and where it sits."""
    name: str
    origin: tuple[float, float, float]
    up: tuple[float, float, float]
    uv: callable  # model point (x, y, z) -> (u, v), the projection's own coordinates
    at: tuple[float, float]  # paper offset

    def paper(self, p) -> tuple[float, float]:
        u, v = self.uv(p)
        return u + self.at[0], v + self.at[1]

    def project(self, solid) -> tuple[list[Edge], list[Edge]]:
        vis, hid = solid.project_to_viewport(self.origin, self.up, look_at=(0, 0, 0))
        shift = Pos(self.at[0], self.at[1], 0)
        return [shift * e for e in vis], [shift * e for e in hid]

    def check(self, solid, vis) -> None:
        """The projection's extent must equal the extent of the solid's corners through `uv`: the views are
        aligned by this mapping, so a wrong sign or axis fails here instead of on paper."""
        bb = solid.bounding_box()
        pts = [self.paper((x, y, z)) for x in (bb.min.X, bb.max.X) for y in (bb.min.Y, bb.max.Y) for z in (bb.min.Z, bb.max.Z)]
        got = Compound(vis).bounding_box()
        for have, want in ((got.min.X, min(p[0] for p in pts)), (got.max.X, max(p[0] for p in pts)),
                           (got.min.Y, min(p[1] for p in pts)), (got.max.Y, max(p[1] for p in pts))):
            assert abs(have - want) < 1e-3, f"view {self.name}: extent {have} != {want}"


@dataclass(frozen=True)
class Dim:
    """A linear dimension between two model points, in one view. `at` is where the dimension line sits,
    in the view's own u (vertical dimensions) or v (horizontal ones), so a chain shares one line."""
    name: str
    view: str
    a: tuple[float, float, float]
    b: tuple[float, float, float]
    at: float
    tag: str = ""  # "A" assumed tool dimension, "M" measured on the pegboard, "" computed from the model


def linear(d: Dim, views: dict[str, View], dr: Draft, short: float = 12.0) -> tuple[list, float]:
    """The dimension's shapes and its value. A plumb dimension shorter than `short` gets its label set
    horizontally beside the line: the library's own rotated label would lie across the arrows."""
    v = views[d.view]
    (ua, va), (ub, vb) = v.uv(d.a), v.uv(d.b)
    pa, pb = v.paper(d.a), v.paper(d.b)
    horizontal = abs(va - vb) < 1e-6
    vertical = abs(ua - ub) < 1e-6
    assert horizontal != vertical, f"{d.name}: points must be level or plumb in the view"
    off = (0.0, d.at - va) if horizontal else (d.at - ua, 0.0)
    value = abs(ua - ub) if horizontal else abs(va - vb)
    label = f"{value:.1f}{d.tag}"
    if vertical and value < short:
        e = ExtensionLine(border=[pa, pb], offset=off, draft=dr, label=" ")
        return [e, text(label, dr.font_size, (pa[0] + off[0] + 2.5, (pa[1] + pb[1]) / 2), "l")], value
    return [ExtensionLine(border=[pa, pb], offset=off, draft=dr, label=label)], value


class Sheet:
    def __init__(self) -> None:
        self.shapes: dict[str, list] = {k: [] for k in LAYERS}

    def add(self, layer: str, *shapes) -> None:
        for s in shapes:
            if s is not None:
                self.shapes[layer].append(s)

    def write(self, stem: Path) -> None:
        svg = ExportSVG(scale=1, fit_to_stroke=True)
        dxf = ExportDXF()
        for name, (w, lt, fill, rgb) in LAYERS.items():
            svg.add_layer(name, fill_color=rgb if fill else None, line_color=rgb, line_weight=w, line_type=lt)
            dxf.add_layer(name, line_weight=w, line_type=lt)
        for name, shapes in self.shapes.items():
            for s in shapes:
                svg.add_shape(s, layer=name)
                dxf.add_shape(s, layer=name)
        stem.parent.mkdir(parents=True, exist_ok=True)
        svg.write(str(stem.with_suffix(".svg")))
        dxf.write(str(stem.with_suffix(".dxf")))
        # fit_to_stroke crops to the drawn extent; pin the root to the A4 page (origin at its centre) so the
        # SVG, and the PDF made from it, are exactly 297 x 210 mm and 1 user unit is 1 mm.
        p = stem.with_suffix(".svg")
        s = p.read_text()
        s = re.sub(r'<svg width="[^"]*" height="[^"]*" viewBox="[^"]*"',
                   f'<svg width="{PAGE[0]}mm" height="{PAGE[1]}mm" viewBox="{-PAGE[0] / 2} {-PAGE[1] / 2} {PAGE[0]} {PAGE[1]}"', s, 1)
        p.write_text(s)
