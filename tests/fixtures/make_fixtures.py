"""Generate the synthetic Before/After workbooks used by the test suite.

The scenarios follow the simulated datasets described in SI Appendix 2 of
Galea et al. (PNAS 2017): uniform uniaxial extension, rotation, extension plus
rotation, and a unit cube expanding to two units. A scenario with random
displacements is added as a general regression case.

Run with:  uv run python tests/fixtures/make_fixtures.py
The generated .xlsx files are committed, so this only needs re-running if a
scenario changes (which also invalidates tests/golden/).
"""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
N_POINTS = 40
FIELD = np.array([512.0, 1024.0, 20.0])  # x, y, z size of a confocal stack


def slab(seed: int) -> np.ndarray:
    """Random points in a thin slab, with one point pinned near the origin."""
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0.05, 0.95, size=(N_POINTS, 3)) * FIELD
    pts[0] = [1.0, 1.0, 1.0]
    return pts.round(3)


def rotate_z(pts: np.ndarray, degrees: float) -> np.ndarray:
    t = np.deg2rad(degrees)
    rot = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    return pts @ rot.T


def scenarios() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    base = slab(seed=20170612)
    stretch = np.array([1.1, 1.0, 1.0])

    cube = np.array(
        [[x, y, z] for x in (0.0, 1.0) for y in (0.0, 1.0) for z in (0.0, 1.0)]
    )

    rng = np.random.default_rng(42)
    noisy = base + rng.normal(scale=[6.0, 6.0, 0.6], size=base.shape)

    return {
        "uniaxial": (base, base * stretch),
        "rotation": (base, rotate_z(base, 10.0)),
        "uniaxial_rotation": (base, rotate_z(base * stretch, 10.0)),
        "cube": (cube, cube * 2.0),
        "random": (base, noisy.round(3)),
    }


def write(name: str, before: np.ndarray, after: np.ndarray) -> None:
    ids = np.arange(1, len(before) + 1)
    with pd.ExcelWriter(HERE / f"{name}.xlsx") as writer:
        for sheet, pts in (("Before", before), ("After", after)):
            df = pd.DataFrame(pts, columns=["x", "y", "z"])
            df.insert(0, "id", ids)
            df.to_excel(writer, sheet_name=sheet, index=False)


if __name__ == "__main__":
    for name, (before, after) in scenarios().items():
        write(name, before, after)
        print(f"wrote {name}.xlsx ({len(before)} points)")
