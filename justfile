# CAD as code (`dotf fab ...`): build123d models exported to STEP and STL for the slicer.
# Runs from this directory (just modules cd to their source dir), so every path here is
# relative. Layout and rationale: README.md.

default:
    @just --justfile {{justfile()}} --list fab

# Check every model: valid solid, expected size, fit constraints
test:
    uv run pytest -q

# Write build/<model>.step and build/<model>.stl for every registered model
export:
    uv run python export.py
