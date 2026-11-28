"""Model registry: name -> zero-argument function returning the shape at its default parameters."""

from . import bend, bird_clip, clip, demo_plate, inchworm, mount, outside_corner, peg_coupon, plier_holder, plier_holder2, plier_rack, snail

MODELS = {
    "clip": clip.make,
    "bird-clip": bird_clip.make,
    "demo-plate": demo_plate.make,
    "door-inside-corner": bend.turn,
    "wall-corner": bend.wall_corner,
    "door-corner": outside_corner.make,
    "mount-key": mount.key,
    "peg-coupon": peg_coupon.make,
    "plier-holder": plier_holder.printed,
    "plier-holder-2": plier_holder2.printed,
    "plier-holder-2-coupon": plier_holder2.printed_coupon,
    "plier-rack": plier_rack.printed,
    "plier-rack-post": plier_rack.printed_post,
    "plier-rack-loops-1": plier_rack.printed_loops1,
    "plier-rack-loops-2": plier_rack.printed_loops2,
    "plier-rack-loops-3": plier_rack.printed_loops3,
    "plier-rack-anchors": plier_rack.anchors,
    "plier-rack-anchors-wider": plier_rack.anchors_wider,
    "plier-rack-anchors-thicker": plier_rack.anchors_thicker,
    "snail": snail.make,
    "inchworm": inchworm.make,
}
