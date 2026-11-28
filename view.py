"""Show a registered model in the OCP viewer, and show it again whenever a model file changes.

The viewer is a separate, long-running process (`dotf fab viewer`) with a page in the browser.
This script only sends geometry to it, so each resend keeps the camera where you left it.

    uv run python view.py wall-corner           send once
    uv run python view.py wall-corner --watch   resend on every save under models/

Watching reruns this file in a fresh interpreter each time, so an edit is never hidden by a stale
import and a model that raises just prints its traceback until the next save.
"""

import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent


def show(name: str) -> None:
    from ocp_viewer import show as send

    from models import MODELS
    from render import measurements

    if name not in MODELS:
        sys.exit(f"unknown model {name}; known: {', '.join(MODELS)}")
    part = MODELS[name]()
    send(part, names=[name])
    print(f"{time.strftime('%H:%M:%S')}  {name}: {measurements(part)}", flush=True)


def stamp() -> float:
    return max(p.stat().st_mtime for p in (HERE / "models").glob("*.py"))


def watch(name: str) -> None:
    seen = None
    while True:
        if (now := stamp()) != seen:
            seen = now
            subprocess.run([sys.executable, __file__, name], cwd=HERE)
        time.sleep(0.3)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--watch"]
    if len(args) != 1:
        sys.exit(__doc__)
    try:
        watch(args[0]) if "--watch" in sys.argv else show(args[0])
    except KeyboardInterrupt:
        pass
