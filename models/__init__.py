"""Model registry: name -> zero-argument function returning the shape at its default parameters."""

from . import bend, bird_clip, clip, demo_plate

MODELS = {
    "clip": clip.make,
    "bird-clip": bird_clip.make,
    "demo-plate": demo_plate.make,
    "turn": bend.turn,
    "corner-concave": bend.concave_corner,
    "corner-convex": bend.convex_corner,
}
