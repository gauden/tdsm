# TDSM — Tissue Deformation and Strain Measurement

TDSM is a small Python command-line tool that measures tissue deformation from
the positions of the same cells before and after an event such as a laser
ablation. It takes the 3D centroids of matched cells, builds a Delaunay
triangulation, and reports displacement and strain for each element of the
mesh.

It was written for, and published with:

> Galea GL, et al. Biomechanical coupling facilitates spinal neural tube closure
> in mouse embryos. *Proc Natl Acad Sci USA* 2017; 114(26):E5177–E5186.
> [doi:10.1073/pnas.1700934114](https://doi.org/10.1073/pnas.1700934114)

The method is described in SI Appendix sections 2 and 3 of that paper.

## Status of this repository

Version 2.0 runs on current Python and corrects two measures: area strain and
volume strain. All other values are the same as in the published version. See
[Changes from the published version](#changes-from-the-published-version).

- The tag `v1.1.0` marks a port to current Python that computes exactly the
  same values as the published version.
- The tag `published-pnas-2017` marks the published version (Python 2.7). In
  that commit `LICENSE`, `data_manager.py`, `tdsm.py`, `visuals.py` and
  `termui.py` are byte-identical to Datasets S1–S5 of the paper.
- Commits before that tag are the development history from August–September
  2015.
- `prototypes/` holds exploratory notebooks from development. They are not part
  of the published code and have not been ported.

### How the results are checked

The published code was run under Python 2.7 (numpy 1.9, scipy 0.16, pandas
0.16) on the synthetic workbooks in `tests/fixtures/`, and its output tables
were saved in `tests/golden/`. The test suite requires every value in those
tables to be reproduced, with two exceptions: the published "area strain"
values are compared with the `mean_edge_strain` columns, and the published
volume strain is compared with the absolute value of the current one.
`tests/golden/legacy/make_golden.sh` regenerates the tables with Docker.

The corrected area and volume strains are checked against values worked out
by hand for a uniform stretch, a rotation and a cube doubling in size.

Plots are checked only for running without error. Matplotlib's 3D drawing has
changed since 2015, so images are not pixel-identical to the originals.

## Requirements and installation

Python 3.14 or later. Dependencies (numpy, scipy, pandas 3, matplotlib,
openpyxl, click, Pillow) are declared in `pyproject.toml` and pinned in
`uv.lock`.

With [uv](https://docs.astral.sh/uv/), from a clone of this repository:

```bash
uv sync
```

```bash
uv run pytest
```

ImageMagick is no longer needed: animated GIFs are now written with Pillow.

## Input

One Excel workbook (`.xlsx`) with two sheets named exactly `Before` and
`After`. Each sheet has four columns:

| Column | Content |
|---|---|
| A | `id` — a unique identifier for each cell, the same in both sheets |
| B–D | `x`, `y`, `z` — the centroid of that cell |

Both sheets must list the same ids. In the paper, centroids came from the
ImageJ 3D Object Counter, and the image stacks were registered before export.

## Usage

```bash
uv run tdsm path/to/points.xlsx --dim="512, 1024, 20"
```

This runs the analysis and writes the results workbook. Adding `--quiver` or
`--wireframe` also opens an interactive 3D plot.

```bash
uv run tdsm path/to/points.xlsx --dim="512, 1024, 20" --wireframe --quiver --plot="Before" --masking=100 --scale=5 --quiver_data="means" --anim="BeforeMeans"
```

| Option | Default | Meaning |
|---|---|---|
| `--dim` | none (required) | Size of the imaged field as `"x, y, z"`. Used only to scale strain arrows in plots |
| `--quiver` | off | Draw arrows |
| `--quiver_data` | `orig` | What the arrows show: `orig` (displacement relative to the point nearest the origin), `means` (displacement relative to the mean position) or `strains` (normalised x/y/z strain of each triangle) |
| `--wireframe` | off | Draw the triangulation |
| `--plot` | `Before` | Which sheet's coordinates the wireframe uses |
| `--masking` | all | Number of arrows to draw, chosen at random |
| `--seed` | 1234 | Random seed for that choice |
| `--scale` | 1.0 | Arrow length multiplier |
| `--anim` | none | File name for a rotating animated GIF of the plot |
| `--neighbour`, `--hilite` | | Accepted but have no effect in this version |

## Output

For an input `points.xlsx`, everything is written beside it in
`points_output/`:

- `data/points_results.xlsx` — the results workbook
- `img/` — animated GIFs, with the individual frames (PNG) under `tmp/`
- `.cache-v2/` — pickled intermediate tables (see Limitations)

The results workbook contains copies of the input sheets and these sheets:

| Sheet | One row per | Content |
|---|---|---|
| `Strain` | triangle | x, y, z strain from the triangle's axis-aligned bounding box, raw and normalised |
| `Shear` | triangle | xy, zy, zx shear from the same bounding boxes, raw and normalised |
| `Lengths` | triangle | Centroid and bounding-box extents in each sheet |
| `Edges` | edge | Length before and after, and edge strain |
| `Areas` | triangle | Area before and after; `area_strain` and `mean_edge_strain`, each raw and normalised (`norm_…`) |
| `Volumes` | tetrahedron | Volume before and after; signed volume strain, raw and normalised |
| `Displacement_Origin`, `Displacement_Mean` | cell | Displacement after centring on the point nearest the origin, or on the mean position |
| `Mapping` | | Lookup table linking tetrahedra, triangles, edges and vertices |

## How the measures are calculated

- **Mesh.** A 3D Delaunay triangulation is computed on the `Before` centroids.
  The same connections are applied to the `After` centroids. The triangles are
  the faces of the resulting tetrahedra.
- **Normal strain.** (after − before) / before, for the x, y and z extents of
  each triangle's bounding box.
- **Shear.** The change in arctan(width / height) of the bounding box, in
  radians, for each pair of axes.
- **Area strain.** (after area − before area) / before area for each
  triangle, as defined in the paper's SI.
- **Mean edge strain.** The mean of the length strains of a triangle's three
  edges. Versions 1.x reported this as "area strain"; see
  [Changes from the published version](#changes-from-the-published-version).
- **Volume strain.** (after volume − before volume) / before volume for each
  tetrahedron. Negative values mean the tetrahedron has shrunk.
- **Normalisation.** Each triangle's value is replaced by a weighted average
  over itself and the triangles that share an edge with it. Normal strains are
  weighted by length in that direction; shear, area strain and mean edge
  strain are weighted by triangle area before deformation. Volume strain is
  averaged over face-sharing tetrahedra, weighted by volume before
  deformation.
- **Displacement.** After − before for each cell, once both sheets have been
  centred.

## Changes from the published version

Version 2.0 changes two results. To reproduce the published numbers exactly,
use version 1.1.0 (Python 3) or the tag `published-pnas-2017` (Python 2.7).

- **Area strain is now the change in triangle area.** In the published code
  the columns `mean_area_strain` and `norm_area_strain` held the mean strain of
  a triangle's three edges, not the area strain defined in the paper's SI, and
  the area after deformation was not computed. Those values are still
  reported, unchanged, as `mean_edge_strain` and `norm_mean_edge_strain`.
  `area_strain` and `norm_area_strain` now follow the SI definition. Both
  measures are unaffected by rotation, but they differ in size: for a small
  stretch in the plane of a triangle, area strain is about twice the mean
  edge strain.
- **Volume strain is signed.** The published code stored its absolute value,
  so expansion and compression could not be told apart. Normalised volume
  strain is now an average of signed values, so it differs from the published
  value wherever neighbouring tetrahedra change in opposite directions.
- The before-area column of the `Areas` sheet is named `Before` (was `areas`),
  matching the `Volumes` sheet.

## Limitations to be aware of

- **Results are cached and the cache is never invalidated.** If
  `points_output/.cache-v2/` exists, tables are loaded from it, including the
  input data. After changing the input workbook, delete that folder before
  running again.
- **Volumes are unsigned.** A tetrahedron that turns inside out between
  `Before` and `After` is not detected; its volume strain is calculated from
  the two absolute volumes.
- **Bounding-box strains and shear depend on orientation.** A rotation of the
  tissue changes them even when no deformation has occurred.
- **Sheet names are fixed** as `Before` and `After`.
- **A settings file is written** to `~/.tdsm/config.json` on each run.
- **`termui.py` is not used by TDSM.** It was among the published files, and
  is kept for that reason. It is a demonstration script for the Click library's
  terminal helpers.
- **Only synthetic test data is included.** No workbook from the paper's
  experiments is in the repository.

## Licence

Modified (3-Clause) BSD. See [LICENSE](LICENSE).
