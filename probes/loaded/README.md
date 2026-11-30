# loaded probe: tools in the hammer saddle (all tool dimensions ASSUMED)

Run from the repository root:

    uv run python -m probes.loaded.tools      # the three stand-ins, bounding boxes and centroids
    uv run python -m probes.loaded.seat       # six pairings: seat, booleans, distances -> build/probes/loaded/results.json
    uv run python -m probes.loaded.pictures   # PNG sheets + GLB per pairing (about 2 min)
    blender -b -P probes/loaded/blender_render.py -- in.glb out.png   # Cycles CPU, about 30 s

Outputs are in build/probes/loaded/. Geometry only: no friction, no weight, no stiffness.
