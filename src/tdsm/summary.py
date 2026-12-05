"""Summary statistics of the main measures of an analysis."""

import numpy as np
import pandas as pd

from tdsm.analysis import Analysis

BARS = "▁▂▃▄▅▆▇█"


def histogram(values: np.ndarray, bins: int = 16) -> str:
    """A one-line bar chart of the distribution of the finite `values`.

    A single full bar means that all the values are equal.
    """
    values = values[np.isfinite(values)]
    if values.size == 0:
        return ""
    low, high = values.min(), values.max()
    if high - low <= 1e-9 * max(1.0, abs(low), abs(high)):
        return BARS[-1]  # every value is the same, to rounding error
    counts, _ = np.histogram(values, bins=bins)
    heights = np.ceil(counts / counts.max() * (len(BARS) - 1)).astype(int)
    return "".join(BARS[h] if c else " " for h, c in zip(heights, counts, strict=True))


def measures(analysis: Analysis) -> dict[tuple[str, str], pd.Series]:
    """The main measures, keyed by (name, element each value belongs to)."""
    moved = analysis.displacement_mean[[f"{a}_displacement" for a in "xyz"]]
    return {
        ("Edge strain", "edge"): analysis.edges.euclidean_strain,
        ("Area strain", "triangle"): analysis.areas.area_strain,
        ("Area strain, normalised", "triangle"): analysis.areas.norm_area_strain,
        ("Mean edge strain", "triangle"): analysis.areas.mean_edge_strain,
        ("Volume strain", "tetrahedron"): analysis.volumes.volume_strain,
        ("Volume strain, normalised", "tetrahedron"): (
            analysis.volumes.norm_volume_strain
        ),
        **{
            (f"{axis} strain, normalised", "triangle"): (
                analysis.strain[f"norm_{axis}_strain"]
            )
            for axis in "xyz"
        },
        **{
            (f"{u}{v} shear, normalised", "triangle"): (
                analysis.shear[f"{u}_{v}_shear_norm"]
            )
            for u, v in (("x", "y"), ("z", "y"), ("z", "x"))
        },
        ("Distance moved from mean", "cell"): pd.Series(
            np.linalg.norm(moved.to_numpy(), axis=1), index=moved.index
        ),
    }


def summarise(analysis: Analysis) -> pd.DataFrame:
    """One row per measure: how many values are defined, their mean, standard
    deviation, minimum, median and maximum, and a bar chart of their spread.

    Undefined values (where a length, area or volume was zero before) are
    left out.
    """
    rows = []
    for (name, element), series in measures(analysis).items():
        values = series.to_numpy(dtype=float)
        values = values[np.isfinite(values)]
        defined = values.size > 0
        rows.append(
            {
                "measure": name,
                "spread": histogram(values),
                "per": element,
                "n": values.size,
                "mean": values.mean() if defined else np.nan,
                "sd": values.std(ddof=1) if values.size > 1 else np.nan,
                "min": values.min() if defined else np.nan,
                "median": np.median(values) if defined else np.nan,
                "max": values.max() if defined else np.nan,
            }
        )
    return pd.DataFrame(rows)
