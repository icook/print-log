"""Hex8 voxel FEA + SIMP topology optimisation for the saddle probe. mm, N, MPa. All material values ASSUMED.

Stiffness assembly maps every element matrix straight into the CSC data array by a precomputed index, so each
iteration is a bincount, a CHOLMOD factor and three solves.
"""

import time
from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp
from scipy.ndimage import distance_transform_edt
from sksparse.cholmod import cho_factor

import voxel as V

E0, NU, EMIN = 2000.0, 0.38, 1e-6  # PETG values of studies/materials.py (ASSUMED); the brief says PLA, same order
SKIN = 1.0  # mm, skin thickness, full density (ASSUMED in the brief)
INFILL = 0.15
NN = (V.NX + 1, V.NY + 1, V.NZ + 1)
CORNER = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)])
SIGN = 2 * CORNER - 1  # natural-coordinate signs of the 8 corners


def node_id(i, j, k):
    return (i * NN[1] + j) * NN[2] + k


def _bmat(xi, eta, ze):
    """Strain-displacement matrix (6 x 24) of a unit cube at natural point (xi, eta, ze); Voigt, engineering shear."""
    d = np.zeros((3, 8))
    for n, (a, b, c) in enumerate(SIGN):
        d[0, n] = a * (1 + b * eta) * (1 + c * ze) / 8
        d[1, n] = b * (1 + a * xi) * (1 + c * ze) / 8
        d[2, n] = c * (1 + a * xi) * (1 + b * eta) / 8
    d *= 2.0 / V.H  # d/dxi -> d/dx
    B = np.zeros((6, 24))
    for n in range(8):
        dx, dy, dz = d[:, n]
        B[0, 3 * n] = dx
        B[1, 3 * n + 1] = dy
        B[2, 3 * n + 2] = dz
        B[3, 3 * n], B[3, 3 * n + 1] = dy, dx
        B[4, 3 * n + 1], B[4, 3 * n + 2] = dz, dy
        B[5, 3 * n], B[5, 3 * n + 2] = dz, dx
    return B


def _dmat(E=1.0, nu=NU):
    lam, mu = E * nu / ((1 + nu) * (1 - 2 * nu)), E / (2 * (1 + nu))
    D = np.zeros((6, 6))
    D[:3, :3] = lam
    D[range(3), range(3)] += 2 * mu
    D[range(3, 6), range(3, 6)] = mu
    return D


g = 1 / np.sqrt(3)
KE = sum(_bmat(a * g, b * g, c * g).T @ _dmat() @ _bmat(a * g, b * g, c * g) * (V.H / 2) ** 3 for a in (-1, 1) for b in (-1, 1) for c in (-1, 1))
B0 = _bmat(0, 0, 0)


def solid_skin_fraction(occ: np.ndarray, skin: float = SKIN) -> np.ndarray:
    """Per occupied voxel, the fraction of its volume that is skin (within `skin` mm of any surface), 0..1.
    Distance from a voxel's centre to the nearest empty voxel's centre, less half a voxel, is the depth of its
    near face; the voxel spans a depth H deeper."""
    pad = np.pad(occ, 1)
    d = distance_transform_edt(pad, sampling=V.H)[1:-1, 1:-1, 1:-1] - V.H / 2
    s = np.clip((skin - (d - V.H / 2)) / V.H, 0, 1)
    return np.where(occ, s, 0.0)


@dataclass
class Model:
    occ: np.ndarray  # (NX,NY,NZ) bool, every voxel that exists
    fixed: np.ndarray  # (NX+1,NY+1,NZ+1) bool nodes held in all three directions
    loads: list  # three (name, force-vector dict) as full dof vectors keyed by name; set in `setup`


def keyway_nodes(d: dict) -> np.ndarray:
    """Nodes on faces between a wall voxel and a keyway void voxel: the supports (held in all three directions)."""
    fx = np.zeros(NN, bool)
    solid, void = d["wall"], d["keyway"]
    for ax in range(3):
        for s in (1, -1):
            nb = np.zeros_like(void)  # nb[idx] = void[idx + s*e_ax]
            src = [slice(None)] * 3
            dst = [slice(None)] * 3
            src[ax] = slice(1, None) if s == 1 else slice(0, -1)
            dst[ax] = slice(0, -1) if s == 1 else slice(1, None)
            nb[tuple(dst)] = void[tuple(src)]
            for i, j, k in zip(*np.nonzero(solid & nb)):
                for c in CORNER:
                    if c[ax] == (1 if s == 1 else 0):
                        fx[i + c[0], j + c[1], k + c[2]] = True
    return fx


def up_faces(occ: np.ndarray) -> np.ndarray:
    above = np.zeros_like(occ)
    above[:, :, :-1] = occ[:, :, 1:]
    return occ & ~above


def top_layers(occ: np.ndarray, layers: int = V.SKIN_TOP) -> np.ndarray:
    """The `layers` voxels under every upward-facing exposed face."""
    out = np.zeros_like(occ)
    cur = up_faces(occ)
    for _ in range(layers):
        out |= cur
        cur = np.zeros_like(occ)
        cur[:, :, :-1] = out[:, :, 1:]
        cur &= occ
        cur &= ~out
    return out


def load_vectors(occ: np.ndarray, d: dict, half: float = 29.0) -> dict[str, np.ndarray]:
    """Three load cases as dof vectors. Force spread evenly over the arms' upward faces in a y window, then 1/4 to
    each face corner. Vertical cases: 6.9 N down in total over both arms (ASSUMED brief); case 3: 5 N in +x on the
    +x arm only, at the front."""
    x, y, z = V.centres()
    X, Y = x[:, None, None], y[None, :, None]
    face = up_faces(occ) & (np.abs(X) >= 19) & (np.abs(X) <= half) & (Y > 20.7) & (Y < 65.7)
    cases = {
        "front6.9N": (face & (Y >= 37.7), (0, 0, -6.9)),
        "back6.9N": (face & (Y <= 48.7), (0, 0, -6.9)),
        "side5N": (face & (Y >= 50.7) & (X > 0), (5.0, 0, 0)),
    }
    out = {}
    for name, (mask, f) in cases.items():
        F = np.zeros(NN + (3,))
        n = mask.sum()
        for i, j, k in zip(*np.nonzero(mask)):
            for c in CORNER:
                if c[2] == 1:  # the upper face's four corners
                    F[i + c[0], j + c[1], k + 1] += np.array(f) / n / 4
        out[name] = F
    return out


class Fea:
    """Assembly + solve for a fixed set of active elements (occ) and fixed nodes."""

    def __init__(self, occ: np.ndarray, fixed: np.ndarray):
        self.occ = occ
        ei = np.argwhere(occ)  # (Ne,3)
        self.ei = ei
        self.Ne = len(ei)
        nodes = np.stack([node_id(ei[:, 0] + c[0], ei[:, 1] + c[1], ei[:, 2] + c[2]) for c in CORNER], axis=1)  # (Ne,8)
        used = np.unique(nodes)
        self.node_all = used
        nmap = -np.ones(np.prod(NN), int)
        nmap[used] = np.arange(len(used))
        fx = fixed.ravel()[used]
        dof_of_node = nmap[nodes]  # compact node index (Ne,8)
        alldof = (3 * dof_of_node[:, :, None] + np.arange(3)).reshape(self.Ne, 24)
        free_node = ~fx
        dmap = -np.ones(3 * len(used), int)
        fr = np.repeat(free_node, 3)
        dmap[fr] = np.arange(fr.sum())
        self.nfree = int(fr.sum())
        self.nd = 3 * len(used)
        self.fr = fr
        self.alldof = alldof
        self.edof = dmap[alldof]  # -1 where fixed
        r = np.repeat(self.edof, 24, axis=1).ravel()
        c = np.tile(self.edof, (1, 24)).ravel()
        keep = (r >= 0) & (c >= 0)
        self.keep = keep
        key = r[keep].astype(np.int64) * self.nfree + c[keep]
        uniq, inv = np.unique(key, return_inverse=True)
        self.inv = inv.astype(np.int32)
        self.rows, self.cols = (uniq // self.nfree), (uniq % self.nfree)
        order = np.lexsort((self.rows, self.cols))  # CSC: sort by column then row
        self.csc_order = order
        rank = np.empty_like(order)
        rank[order] = np.arange(len(order))
        self.inv = rank[self.inv].astype(np.int32)
        self.indices = self.rows[order].astype(np.int32)
        cc = self.cols[order]
        self.indptr = np.concatenate([[0], np.cumsum(np.bincount(cc, minlength=self.nfree))]).astype(np.int32)

    def stiff(self, E: np.ndarray):
        vals = (E[:, None, None] * KE[None]).reshape(-1)[self.keep]
        data = np.bincount(self.inv, weights=vals, minlength=len(self.indices))
        return sp.csc_matrix((data, self.indices, self.indptr), shape=(self.nfree, self.nfree))

    def rhs(self, F: np.ndarray):
        flat = F.reshape(-1, 3)[self.node_all].reshape(-1)
        return flat[self.fr]

    def solve(self, E: np.ndarray, Fs: list[np.ndarray]):
        K = self.stiff(E)
        fac = cho_factor(K)
        us = []
        for F in Fs:
            u = np.zeros(self.nd)
            u[self.fr] = fac.solve(self.rhs(F))
            us.append(u)
        return us

    def energies(self, u: np.ndarray):
        """Element strain energy at unit E: u_e^T KE u_e."""
        ue = u[self.alldof]
        return np.einsum("ei,ij,ej->e", ue, KE, ue)

    def vm_centre(self, u: np.ndarray, E: np.ndarray):
        """von Mises (MPa) at each element's centre for modulus E per element, and the full strain."""
        eps = u[self.alldof] @ B0.T  # (Ne,6)
        D1 = _dmat()
        sig = (eps @ D1.T) * E[:, None]
        s = sig
        vm = np.sqrt(
            0.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2) + 3 * (s[:, 3] ** 2 + s[:, 4] ** 2 + s[:, 5] ** 2)
        )
        return vm, eps

    def field(self, vec: np.ndarray):
        out = np.zeros(self.occ.shape)
        out[self.occ] = vec
        return out


def load_case_force(F: np.ndarray) -> float:
    return float(np.linalg.norm(F.reshape(-1, 3).sum(0)))


# --------------------------------------------------------------------------------------- evaluation
def young_map(occ, fraction: float | None, mode: str):
    """E per voxel. mode 'solid': E0. 'bend': skin E0, interior E0*f^2. 'axial': interior E0*f. f is the infill."""
    if mode == "solid":
        return np.where(occ, E0, 0.0), np.where(occ, 1.0, 0.0)
    f = INFILL if fraction is None else fraction
    s = solid_skin_fraction(occ)
    k = f**2 if mode == "bend" else f
    Eeff = E0 * (s + (1 - s) * k)
    fill = s + (1 - s) * f  # filament per voxel, in voxel volumes
    return np.where(occ, Eeff, 0.0), np.where(occ, fill, 0.0)


def evaluate(occ, fixed, Fs: dict, mode: str, fraction=None, near_support=3, fea: Fea | None = None):
    """The comparison row: filament cm3, compliance per case, deflection, peak von Mises in the skin material."""
    Eg, fill = young_map(occ, fraction, mode)
    fea = fea or Fea(occ, fixed)
    Ee = Eg[occ]
    names = list(Fs)
    us = fea.solve(Ee, [Fs[n] for n in names])
    res = {"filament_cm3": float(fill[occ].sum() * V.H**3 / 1000), "solid_cm3": float(occ.sum() * V.H**3 / 1000)}
    sk = solid_skin_fraction(occ)[occ]
    # elements to leave out of the peak: within `near_support` voxels of a fixed node
    fxm = np.zeros(occ.shape, bool)
    for i, j, k in zip(*np.nonzero(fixed)):
        fxm[max(i - 1, 0) : i + 1, max(j - 1, 0) : j + 1, max(k - 1, 0) : k + 1] = True
    far = distance_transform_edt(~fxm)[occ] > near_support
    # in an interior (infill) voxel the strain is that of the skin material but the voxel carries a smeared
    # modulus; the peak is taken on voxels that are at least half skin, with the solid modulus
    for n, u in zip(names, us):
        F = Fs[n]
        comp = float(fea.rhs(F) @ u[fea.fr])
        res[f"C_{n}"] = comp  # N.mm
        res[f"defl_{n}"] = comp / load_case_force(F)  # mm, mean along the load
        vm, _ = fea.vm_centre(u, np.where(Ee > 0, E0, 0.0))
        m = far & ((sk >= 0.5) | (mode == 'solid'))
        res[f"vm_{n}"] = float(vm[m].max())
        res[f"vm99_{n}"] = float(np.percentile(vm[m], 99))
    return res, us, fea
