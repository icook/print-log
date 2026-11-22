"""Model registry: name -> zero-argument function returning the part at its default parameters."""

from . import clip

MODELS = {
    "clip": clip.make,
}
