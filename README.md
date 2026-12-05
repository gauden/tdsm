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

This is an archive of the code as published. It is not maintained and has not
been ported to current Python.

- The tag `published-pnas-2017` marks the published version. In that commit
  `LICENSE`, `data_manager.py`, `tdsm.py`, `visuals.py` and `termui.py` are
  byte-identical to Datasets S1–S5 of the paper.
- Earlier commits are the development history from August–September 2015.
- `prototypes/` holds exploratory notebooks from development. They are not part
  of the published code.

## Requirements

The code targets **Python 2.7** and the scientific Python stack of 2015–2016
(it was developed with the Anaconda distribution). It does not run on Python 3
or on current pandas.

| Package | Used for | Note |
|---|---|---|
| numpy, scipy | Arrays, Delaunay triangulation | |
| pandas | Data handling, Excel input and output | Needs a release older than 0.20: the code uses `Panel`, `.ix` and `DataFrame.sort` |
| an Excel reader/writer for pandas | `.xlsx` files | e.g. xlrd and openpyxl or XlsxWriter |
| matplotlib | 3D plots | |
| click | Command-line interface | |
| Wand, with ImageMagick | Animated GIFs (`--anim`) | Imported at start-up, so it must be installed even if `--anim` is not used |

No pinned environment file survives from the time, so exact versions are not
recorded.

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
python tdsm.py path/to/points.xlsx --dim="512, 1024, 20"
```

This runs the analysis and writes the results workbook. Adding `--quiver` or
`--wireframe` also opens an interactive 3D plot.

```bash
python tdsm.py path/to/points.xlsx --dim="512, 1024, 20" --wireframe --quiver --plot="Before" --masking=100 --scale=5 --quiver_data="means" --anim="BeforeMeans"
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
- `img/` — animated GIFs, with the individual frames under `tmp/`
- `.cache/` — pickled intermediate tables (see Limitations)

The results workbook contains copies of the input sheets and these sheets:

| Sheet | One row per | Content |
|---|---|---|
| `Strain` | triangle | x, y, z strain from the triangle's axis-aligned bounding box, raw and normalised |
| `Shear` | triangle | xy, zy, zx shear from the same bounding boxes, raw and normalised |
| `Lengths` | triangle | Centroid and bounding-box extents in each sheet |
| `Edges` | edge | Length before and after, and edge strain |
| `Areas` | triangle | Area before, `mean_area_strain`, `norm_area_strain` |
| `Volumes` | tetrahedron | Volume before and after, volume strain, raw and normalised |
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
- **Normalisation.** Each triangle's value is replaced by a weighted average
  over itself and the triangles that share an edge with it. Normal strains are
  weighted by length in that direction; shear and area strain are weighted by
  triangle area. Volume strain is averaged over face-sharing tetrahedra,
  weighted by volume.
- **Displacement.** After − before for each cell, once both sheets have been
  centred.

## Limitations to be aware of

- **The "area strain" columns hold mean edge-length strain.** The paper's SI
  defines area strain as (after area − before area) / before area. In this
  code, `mean_area_strain` is the mean of the strains of a triangle's three
  edges, and `norm_area_strain` is its neighbour-weighted average. The triangle
  area after deformation is not computed. Both quantities are unaffected by
  rotation, but they differ in magnitude.
- **Results are cached and the cache is never invalidated.** If
  `points_output/.cache/` exists, tables are loaded from it, including the
  input data. After changing the input workbook, delete that folder before
  running again.
- **Volume strain is unsigned.** It is stored as an absolute value, so
  expansion and compression are not distinguished.
- **Bounding-box strains and shear depend on orientation.** A rotation of the
  tissue changes them even when no deformation has occurred.
- **Sheet names are fixed** as `Before` and `After`.
- **A settings file is written** to `~/.tdsm/config.json` on each run.
- **`termui.py` is not used by TDSM.** It was among the published files, and
  is kept for that reason. It is a demonstration script for the Click library's
  terminal helpers.
- **No test data or tests are included.**

## Licence

Modified (3-Clause) BSD. See [LICENSE](LICENSE).
