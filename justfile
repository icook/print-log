# CAD as code (`dotf fab ...`): build123d models exported to STEP and STL for the slicer.
# Runs from this directory (just modules cd to their source dir), so every path here is
# relative. Layout and rationale: README.md.

default:
    @just --justfile {{justfile()}} --list fab

# Check models: valid solid, expected size, fit constraints. Four workers; `test -n 0` for one process.
# One model while iterating: `test -k bend`
[positional-arguments]
test *args:
    uv run pytest -q "$@"

# Write build/render/<model>.png (four views, bounding box, volume); every model unless named
render *models:
    uv run python render.py {{models}}

# Start the live viewer; leave it running and open http://127.0.0.1:3939/viewer
viewer:
    uv run python -m ocp_viewer --port 3939

# Show a model in the live viewer and show it again on every save under models/
watch model:
    uv run python view.py {{model}} --watch

# Stress analysis: write build/fea/<study>-<case>.png and print peak tension and movement.
# Add --halve to run again with elements half the size and see what moved, or name=value,value
# after one study to try every combination of its part's parameters.
fea *args:
    uv run python fea.py {{args}}

# Write build/<model>.step and build/<model>.stl; every registered model unless named
export *models:
    uv run python export.py {{models}}
