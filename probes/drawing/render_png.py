"""Rasterise the sheets: uv run --with cairosvg --with pypdf python probes/drawing/render_png.py [width_px]"""
import sys
from pathlib import Path
import cairosvg
from pypdf import PdfWriter

out = Path(__file__).resolve().parents[2] / "build" / "probes" / "drawing"
w = int(sys.argv[1]) if len(sys.argv) > 1 else 2400
for n in (1, 2):
    cairosvg.svg2png(url=str(out / f"hammer-saddle-sheet{n}.svg"), write_to=str(out / f"hammer-saddle-sheet{n}.png"), output_width=w, background_color="white")
    cairosvg.svg2pdf(url=str(out / f"hammer-saddle-sheet{n}.svg"), write_to=str(out / f"hammer-saddle-sheet{n}.pdf"))
m = PdfWriter()
for n in (1, 2):
    m.append(str(out / f"hammer-saddle-sheet{n}.pdf"))
m.write(str(out / "hammer-saddle-drawing.pdf"))
