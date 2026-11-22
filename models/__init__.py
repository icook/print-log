"""Model registry: name -> zero-argument function returning the shape at its default parameters."""

from . import bend, bird_clip, clip, demo_plate, inchworm, mount, outside_corner, snail

MODELS = {
    "clip": clip.make,
    "bird-clip": bird_clip.make,
    "demo-plate": demo_plate.make,
    "turn": bend.turn,
    "inside-corner": bend.concave_corner,
    "wall-corner": outside_corner.wall_corner,
    "door-corner": outside_corner.make,
    "mount-key": mount.key,
    "snail": snail.make,
    "inchworm": inchworm.make,
}
