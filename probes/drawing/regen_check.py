"""Change Saddle parameters and regenerate sheet 1: the dimension values must follow, with no edit to the drawing code."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from models import hammer_saddle as hs
hs.DEFAULT = hs.Saddle(slot=42.0, arm_w=12.0, arm_len=50.0, lip_h=5.0, tilt=6.0)
import hammer_saddle_drawing as d
d.sheet1().write(d.OUT / "regen-check")
