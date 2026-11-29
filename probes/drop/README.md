# drop probe: MuJoCo drop of the hammer stand-in into the hammer saddle

Run from this directory (outputs go to `tools/fab/build/probes/drop/`):

    uv run --project ../.. --with mujoco --with scipy python geometry_check.py   # hulls vs the real solid
    uv run --with mujoco --with matplotlib python experiments.py                 # a, b, c, d, stiffness (~6 min)
    uv run --with mujoco --with matplotlib python plots.py                       # head_vs_time.png, stiffness.png, thresholds
    MUJOCO_GL=egl uv run --with mujoco --with matplotlib python render_drop.py   # frames PNG + GIF

`sim.py` builds the MuJoCo model (saddle hulls from the `Saddle` parameters, hammer = box + cylinder).
All hammer numbers, friction, release heights and impulses are assumed; contact is soft (solref 5 ms, dt 0.1 ms).
