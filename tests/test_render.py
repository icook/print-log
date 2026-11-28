import numpy as np
from PIL import Image

from render import BACKGROUND, render


def test_sheet_shows_the_part_and_states_its_size(tmp_path):
    path, summary = render("clip", tmp_path)
    pixels = np.asarray(Image.open(path))
    drawn = (pixels != BACKGROUND).any(axis=-1).mean()
    assert 0.05 < drawn < 0.6
    assert "8.80 x 7.75 x 12.00" in summary and "1 solid, valid" in summary
