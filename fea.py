"""Stress analysis of the registered studies: where a part is pulled hardest and how far it moves.

A study is a part, a material and one or more load cases (studies/). For each case this meshes the
part into tetrahedra, solves for how every point moves under the load, and writes
build/fea/<study>-<case>.png: four views coloured by tension, with the peak ringed.

    uv run python fea.py                      every study
    uv run python fea.py cantilever           only this one
    uv run python fea.py cantilever --halve   again with elements half the size
    uv run python fea.py plier-holder plate_t=4,5,6 corner_r=3,6
                                              every combination, side by side, one table

Units are mm, N and MPa (1 MPa = 1 N/mm2). The analysis is linear and static: the material is a
perfect spring, the same in every direction, and the load is applied once and held. It ranks one
design against another well. It does not predict the load a print breaks at, because a print fails
at layer bonds and voids that this model does not contain.

Read the result with --halve. A real stress settles as the elements shrink. A peak that keeps
climbing sits on a sharp corner or the edge of a support, where the mathematical answer is
infinite, and says nothing about the part.
"""

import itertools
import os
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import gmsh
import numpy as np
import pyamg
from build123d import export_brep
from PIL import Image, ImageDraw, ImageFont
from scipy.sparse.linalg import cg
from skfem import Basis, BilinearForm, ElementTetP1, ElementTetP2, ElementVector, FacetBasis, Functional, LinearForm
from skfem import Mesh, asm, condense
from skfem.helpers import ddot, sym_grad, trace
from skfem.models.elasticity import lame_parameters, linear_stress
from sksparse.cholmod import CholmodNotPositiveDefiniteError, cho_factor

import render

OUT = Path(__file__).parent / "build" / "fea"
ELEMENT = ElementVector(ElementTetP2())  # movement varies quadratically inside each tetrahedron

# A surface is picked by a test on position: x is an array of shape (3, n), the result n booleans.
Where = Callable[[np.ndarray], np.ndarray]


@dataclass(frozen=True)
class Material:
    name: str
    modulus: float  # Young's modulus, MPa: stress needed per unit of stretch
    poisson: float  # how much it narrows sideways when stretched


@dataclass(frozen=True)
class Rest:
    """A surface that bears on something rigid: it cannot move along one axis, and slides freely.

    push is +1 or -1, the direction along that axis in which the rigid thing can push the part.
    The solver holds the surface both ways; the result says how much of the hold was pulling, which
    a real contact cannot do.
    """

    where: Where
    axis: int
    push: int


@dataclass(frozen=True)
class Case:
    name: str
    force: tuple[float, float, float]  # N in total, spread evenly over `on`
    on: Where
    held: Where | None = None  # surfaces that cannot move at all
    rests: tuple[Rest, ...] = ()


@dataclass(frozen=True)
class Study:
    part: Callable[[], object]
    material: Material
    size: float  # longest element edge, mm; curved faces get smaller ones
    cases: tuple[Case, ...]
    # Places to report on by name, so that designs are compared at the same spot and a support's
    # edge, where the number is meaningless, can be left out.
    watch: tuple[tuple[str, Where], ...] = ()
    up: tuple[float, float, float] | None = None  # which way is up on the printer, in model axes


@dataclass
class Result:
    study: str
    case: Case
    size: float
    unknowns: int
    points: np.ndarray  # (n, 3) corners of the tetrahedra
    surface: np.ndarray  # (m, 3) triangles on the outside, as indices into points
    moved: np.ndarray  # (n, 3) movement of each point, mm
    stress: np.ndarray  # (n, 3, 3) the full stress at each point, MPa
    tension: np.ndarray  # (n,) largest principal stress at each point, MPa; negative is squeezing
    watch: tuple[tuple[str, Where], ...]
    up: tuple[float, float, float] | None
    area: float  # of the loaded surface, mm2
    reaction: np.ndarray  # (3,) what all the supports together push back with, N
    rests: list[tuple[float, float]]  # per Rest: force carried along its axis, and the part pulling

    @property
    def peak(self) -> tuple[float, np.ndarray]:
        """Peak tension in the watched places, or anywhere if none are named."""
        return max((self.worst(where) for _, where in self.watch), key=lambda w: w[0], default=self.worst())

    def worst(self, where: Where | None = None, across=None) -> tuple[float, np.ndarray]:
        """Peak tension among the points `where` picks, and the point.

        With `across`, a direction, it is the pull across planes facing that way: pass the
        printer's up to get the pull that separates layers.
        """
        value = self.tension
        if across is not None:
            n = np.asarray(across, float) / np.linalg.norm(across)
            value = np.einsum("i,nij,j->n", n, self.stress, n)
        picked = np.flatnonzero(where(self.points.T)) if where else np.arange(len(value))
        if not len(picked):
            raise ValueError("a watched place contains no point of the mesh")
        i = picked[value[picked].argmax()]
        return float(value[i]), self.points[i]

    @property
    def travel(self) -> tuple[float, np.ndarray]:
        distance = np.linalg.norm(self.moved, axis=1)
        i = int(distance.argmax())
        return float(distance[i]), self.points[i]

    def near(self, point) -> int:
        """Index of the mesh point closest to `point`."""
        return int(((self.points - np.asarray(point, float)) ** 2).sum(1).argmin())

    def summary(self) -> str:
        travel, where = self.travel
        spot = lambda p: "(" + ", ".join(f"{c:.1f}" for c in p) + ")"  # noqa: E731
        lines = [
            f"{self.study}, {self.case.name}: elements up to {self.size:g} mm, {self.unknowns} unknowns",
            f"  load {spot(self.case.force)} N over {self.area:.1f} mm2; supports answer {spot(self.reaction)} N",
        ]
        for name, place in self.watch or (("anywhere", None),):
            peak, at = self.worst(place)
            line = f"  {name}: peak tension {peak:.2f} MPa at {spot(at)}"
            if self.up:
                line += f"; across the layers {self.worst(place, self.up)[0]:.2f} MPa"
            lines.append(line)
        lines.append(f"  largest movement {travel:.3f} mm at {spot(where)}")
        for rest, (carried, pulling) in zip(self.case.rests, self.rests):
            lines.append(f"  rest on axis {'xyz'[rest.axis]} carries {carried:.2f} N, of which {pulling:.2f} N is pulling")
        return "\n".join(lines)


def mesh(part, size: float) -> Mesh:
    """Fill the part with ten-node tetrahedra no larger than `size`, finer round curves."""
    with tempfile.TemporaryDirectory() as tmp:
        brep, msh = Path(tmp) / "part.brep", Path(tmp) / "part.msh"
        export_brep(part, brep)
        gmsh.initialize()
        try:
            gmsh.option.setNumber("General.Terminal", 0)
            gmsh.model.occ.importShapes(str(brep))
            gmsh.model.occ.synchronize()
            gmsh.option.setNumber("Mesh.MeshSizeMax", size)
            gmsh.option.setNumber("Mesh.MeshSizeMin", size / 8)
            gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 20)  # elements per full circle
            gmsh.option.setNumber("Mesh.ElementOrder", 2)
            gmsh.model.mesh.generate(3)
            gmsh.write(str(msh))
        finally:
            gmsh.finalize()
        return Mesh.load(str(msh))


def _stiffness(lam: float, mu: float) -> BilinearForm:
    """Isotropic linear elasticity, 2 mu e(u):e(v) + lam tr e(u) tr e(v). The same form as skfem's
    `linear_elasticity`, which builds the full stiffness tensor with C() and eye() and assembles
    1.8x slower on the rack's 211,000 unknowns (40.7 s to 22.9 s, matrices equal to 2e-16)."""

    @BilinearForm
    def form(u, v, w):
        eu, ev = sym_grad(u), sym_grad(v)
        return 2.0 * mu * ddot(eu, ev) + lam * trace(eu) * trace(ev)

    return form


@lru_cache(maxsize=2)
def assembled(part: Callable[[], object], material: Material, size: float):
    """The mesh of a part and its stiffness matrix: a third of the work, and the same for every
    load case, so the last two are kept."""
    grid = mesh(part(), size)
    basis = Basis(grid, ELEMENT)
    return grid, basis, asm(_stiffness(*lame_parameters(material.modulus, material.poisson)), basis)


DIRECT_UP_TO = 400_000  # unknowns. Above this a factor would not fit beside the mesh (see _solved)


def _solved(system, rhs, rigid: Callable[[], np.ndarray]) -> np.ndarray:
    """The answer to system @ u = rhs, for a stiffness matrix with its supports applied.

    Up to DIRECT_UP_TO unknowns, by Cholesky factoring (CHOLMOD): at the holder's 241,000 unknowns,
    8 s a case against 50 to 86 s for the iterative way, with a residual of 1e-10 against 1e-6,
    for 0.7 GB more memory (measured). Above that, as at `--halve`, where the mesh alone takes
    ~15 GB, the factor's fill would add 7 GB or more (estimated): conjugate gradients with a
    multigrid preconditioner instead, which is told the six ways the part can move without
    straining, `rigid`.
    """
    if system.shape[0] <= DIRECT_UP_TO:
        return cho_factor(system.tocsc()).solve(rhs)
    multigrid = pyamg.smoothed_aggregation_solver(system.tocsr(), B=rigid(), max_coarse=500)
    u, failed = cg(system, rhs, M=multigrid.aspreconditioner(), rtol=1e-6, maxiter=2000)
    if failed:
        raise RuntimeError("conjugate gradients did not converge")
    return u


def _rigid(basis: Basis, axis: np.ndarray) -> np.ndarray:
    """The three slides and three turns, one column each, over every unknown."""
    x, y, z = basis.doflocs
    slides = [(axis == k).astype(float) for k in range(3)]
    turns = [
        np.select([axis == 0, axis == 1], [-y, x], 0.0),
        np.select([axis == 1, axis == 2], [-z, y], 0.0),
        np.select([axis == 2, axis == 0], [-x, z], 0.0),
    ]
    return np.column_stack(slides + turns)


def solve(name: str, study: Study, case: Case, size: float | None = None) -> Result:
    size = size or study.size
    grid, basis, stiffness = assembled(study.part, study.material, size)
    lam, mu = lame_parameters(study.material.modulus, study.material.poisson)

    outside = lambda where: grid.facets_satisfying(where, boundaries_only=True)  # noqa: E731
    loaded = FacetBasis(grid, ELEMENT, facets=outside(case.on))
    area = float(asm(Functional(lambda w: 1.0 + 0 * w.x[0]), loaded))
    if area <= 0:
        raise ValueError(f"{name}, {case.name}: the load is on no surface of the part")
    pressure = np.array(case.force) / area
    load = asm(LinearForm(lambda v, w: sum(pressure[i] * v[i] for i in range(3))), loaded)

    pinned = [basis.get_dofs(outside(case.held)).all()] if case.held else []
    resting = [basis.get_dofs(outside(r.where)).all([f"u^{r.axis + 1}"]) for r in case.rests]
    fixed = np.unique(np.concatenate(pinned + resting))

    # Solve stiffness @ u = load for the unknowns that are free to move.
    system, rhs, u, free = condense(stiffness, load, D=fixed)
    axis = np.empty(basis.N, int)
    for k in range(3):
        axis[np.concatenate([basis.nodal_dofs[k], basis.edge_dofs[k]])] = k
    try:
        u[free] = _solved(system, rhs, lambda: _rigid(basis, axis)[free])
    except (RuntimeError, CholmodNotPositiveDefiniteError) as e:
        raise RuntimeError(f"{name}, {case.name}: no solution. Do the supports stop every slide and turn?") from e

    # What the supports push back with is whatever the load does not account for.
    residual = stiffness @ u - load
    reaction = np.array([residual[fixed[axis[fixed] == k]].sum() for k in range(3)])
    # A rest only pushes. Where the part's surface pulls on it instead, the rest is acting as glue:
    # that pull is added up from the stress at the surface, since the forces at single points of
    # a ten-node element change sign even under an even pressure.
    to_stress = linear_stress(lam, mu)
    rests = []
    for rest, dofs in zip(case.rests, resting):
        face = FacetBasis(grid, ELEMENT, facets=outside(rest.where))

        def pull(w, rest=rest):
            # Force on the surface along the rest's axis, counted positive when the rest pushes.
            pushed = rest.push * sum(to_stress(sym_grad(w["u"]))[rest.axis, j] * w.n[j] for j in range(3))
            return np.maximum(-pushed, 0.0)

        carried = float((residual[dofs] * rest.push).sum())
        rests.append((carried, float(asm(Functional(pull), face, u=face.interpolate(u)))))

    # Stress comes from how the movement changes from place to place. It is found inside each
    # element, then fitted to the corner points so it can be drawn and compared.
    stress = to_stress(sym_grad(basis.interpolate(u)))
    corners = basis.with_element(ElementTetP1())
    order = corners.nodal_dofs[0]
    tensor = np.empty((len(order), 3, 3))
    for i in range(3):
        for j in range(i, 3):
            tensor[:, i, j] = tensor[:, j, i] = corners.project(stress[i, j])[order]
    tension = np.linalg.eigvalsh(tensor)[:, -1]

    return Result(
        study=name,
        case=case,
        size=size,
        unknowns=len(free),
        points=grid.p[:, : grid.nvertices].T.copy(),
        surface=grid.facets[:, grid.boundary_facets()].T.copy(),
        moved=u[basis.nodal_dofs].T.copy(),
        stress=tensor,
        tension=tension,
        watch=study.watch,
        up=study.up,
        area=area,
        reaction=reaction,
        rests=rests,
    )


def solve_all(name: str, study: Study, size: float | None = None) -> list[Result]:
    """Every load case of a study, in order, solved side by side in threads.

    The cases share one mesh and stiffness matrix, built first: Gmsh is not safe to run from two
    threads, and the cache would build it once per thread. The solves then overlap, since the
    factoring and the sparse products spend much of their time outside Python's lock. The
    holder's four cases at 1.5 mm: 20 s this way against 26 s one after another, one run each
    (measured, 10 cores); with the iterative solver it was 32 s against 55 s for three.
    """
    assembled(study.part, study.material, size or study.size)
    with ThreadPoolExecutor(max_workers=len(study.cases)) as pool:
        return list(pool.map(lambda case: solve(name, study, case, size), study.cases))


def draw(result: Result, out: Path = OUT) -> Path:
    """Four views coloured from no tension (light) to the peak (dark), movement exaggerated."""
    (peak, at), (travel, _) = result.peak, result.travel
    span = np.ptp(result.points, axis=0).max()
    # Exaggerate so the largest movement shows as about a tenth of the part, rounded to 1, 2 or 5.
    wanted = 0.1 * span / travel if travel > 0 else 1.0
    steps = [m * 10.0**e for e in range(-1, 6) for m in (1, 2, 5)]
    times = max([s for s in steps if s <= wanted] or [1.0])
    shape = result.points + times * result.moved
    caption = f"{result.study}, {result.case.name}: shape drawn with movement x{times:g}"
    legend = 44
    page = render.sheet(
        shape,
        result.surface,
        caption,
        values=(result.tension / peak).clip(0, 1),
        mark=shape[result.near(at)],
        extra=legend,
    )
    draw_ = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=15)
    top = page.height - legend
    width = 260
    strip = render.ramp(np.linspace(0, 1, width))[None].repeat(14, axis=0).astype(np.uint8)
    page.paste(Image.fromarray(strip), (12, top + 4))
    note = (
        f"tension, 0 to {peak:.1f} MPa (squeezing drawn as 0).  Ring: the peak."
        f"  Largest movement {travel:.2f} mm."
    )
    draw_.text((24 + width, top + 2), note, fill=(60, 60, 60), font=font)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{result.study}-{result.case.name.replace(' ', '-')}.png"
    page.save(path)
    return path


def variant(job: tuple[str, dict]) -> list[str]:
    """One row per load case for one combination of a sweep: peak tension at each watched place."""
    from studies import STUDIES

    name, changes = job
    study = STUDIES[name](**changes)
    label = " ".join(f"{k}={v:g}" for k, v in changes.items())
    rows = []
    for case in study.cases:
        result = solve(name, study, case)
        cells = []
        for _, place in study.watch or (("anywhere", None),):
            cell = f"{result.worst(place)[0]:6.2f}"
            cells.append(cell + (f"/{result.worst(place, study.up)[0]:6.2f}" if study.up else ""))
        rows.append(f"{label:24s} {case.name:10s} " + "  ".join(cells) + f"  {result.travel[0]:7.3f} mm")
    return rows


def sweep(name: str, values: dict[str, list[float]]) -> None:
    """Every combination of the given parameter values, each in its own process."""
    from studies import STUDIES

    study = STUDIES[name]()
    places = [n for n, _ in study.watch] or ["anywhere"]
    print(f"{name}: peak tension{' / the part across the layers' if study.up else ''}, MPa, at")
    for letter, place in zip("ABCDEFGH", places):
        print(f"  {letter}  {place}")
    width = 13 if study.up else 6
    print(f"{'':35s} " + "  ".join(f"{c:^{width}s}" for c in "ABCDEFGH"[: len(places)]) + "  largest movement")
    jobs = [(name, dict(zip(values, combo))) for combo in itertools.product(*values.values())]
    with ProcessPoolExecutor(max_workers=min(len(jobs), max(1, os.cpu_count() // 2))) as pool:
        for rows in pool.map(variant, jobs):
            print("\n".join(rows), flush=True)


if __name__ == "__main__":
    from studies import STUDIES

    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    values = {k: [float(v) for v in vs.split(",")] for k, vs in (a.split("=") for a in sys.argv[1:] if "=" in a)}
    names = [a for a in sys.argv[1:] if a not in flags and "=" not in a] or list(STUDIES)
    unknown = [n for n in names if n not in STUDIES]
    if unknown:
        sys.exit(f"unknown study {', '.join(unknown)}; known: {', '.join(STUDIES)}")
    if values:
        if len(names) != 1:
            sys.exit("a sweep takes one study, then name=value,value for each parameter to vary")
        sweep(names[0], values)
        sys.exit()
    for name in names:
        study = STUDIES[name]()
        for result in solve_all(name, study):
            print(result.summary())
            if "--halve" in flags:  # one case at a time: at half size the mesh alone takes ~15 GB
                finer = solve(name, study, result.case, study.size / 2)
                print(finer.summary())
                change = lambda a, b: f"{100 * (b - a) / a:+.1f}%"  # noqa: E731
                print(
                    f"  halving the elements: peak tension {change(result.peak[0], finer.peak[0])}, "
                    f"largest movement {change(result.travel[0], finer.travel[0])}"
                )
                result = finer
            print(f"  {draw(result).relative_to(OUT.parent.parent)}")
