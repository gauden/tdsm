<p align="center">
  <img src="docs/icon.svg" width="112" alt="TDSM icon: a mesh of cells with one cell displaced">
</p>

<h1 align="center">TDSM — Tissue Deformation and Strain Measurement</h1>

<p align="center">
  <a href="https://gauden.github.io/tdsm/"><b>▶ Open the app in your browser</b></a>
  &nbsp;·&nbsp;
  <a href="docs/QUICKSTART.md"><b>Quick Start</b></a>
</p>

TDSM is a small Python command-line tool that measures tissue deformation from
the positions of the same cells before and after an event such as a laser
ablation. It takes the 3D centroids of matched cells, builds a Delaunay
triangulation, and reports displacement and strain for each element of the
mesh.

It was written for, and published with, the paper cited below.

## How to cite

**If you use TDSM, in any of its versions or interfaces, please cite:**

> Galea GL, Cho Y-J, Galea G, et al. Biomechanical coupling facilitates spinal neural tube closure in mouse embryos. *Proc Natl Acad Sci U S A* 2017; 114: E5177–86.
> [doi:10.1073/pnas.1700934114](https://doi.org/10.1073/pnas.1700934114)

```bibtex
@article{galeaBiomechanicalCouplingFacilitates2017,
  title   = {Biomechanical coupling facilitates spinal neural tube closure in mouse embryos},
  author  = {Galea, Gabriel L. and Cho, Young-June and Galea, Gauden and Molè, Matteo A. and Rolo, Ana and Savery, Dawn and Moulding, Dale and Culshaw, Lucy H. and Nikolopoulou, Evanthia and Greene, Nicholas D. E. and Copp, Andrew J.},
  journal = {Proceedings of the National Academy of Sciences of the United States of America},
  year    = {2017},
  month   = jun,
  volume  = {114},
  number  = {26},
  pages   = {E5177--E5186},
  issn    = {1091-6490},
  doi     = {10.1073/pnas.1700934114},
}
```

GitHub's "Cite this repository" button gives the same reference, from
[`CITATION.cff`](CITATION.cff).

The method is described in SI Appendix sections 2 and 3 of that paper.

## Status of this repository

Version 2 runs on current Python and updates two measures: area strain and
volume strain. All other values are the same as in the published version. See
[Changes from the published version](#changes-from-the-published-version).
Version 2.1 reorganised the code without changing any result, version 2.2
added the interactive terminal app, and version 2.3 added the browser app.

- The tag `v1.1.0` marks a port to current Python that computes exactly the
  same values as the published version.
- The tag `published-pnas-2017` marks the published version (Python 2.7). In
  that commit `LICENSE`, `data_manager.py`, `tdsm.py`, `visuals.py` and
  `termui.py` are byte-identical to Datasets S1–S5 of the paper. That
  version was published under the Modified BSD licence; see
  [Licence](#licence).
- Commits before that tag are the development history from August–September
  2015.
- Exploratory notebooks (`prototypes/`) and `termui.py`, a demonstration
  script for the Click library that was among the published files but not
  used by TDSM, were removed in version 2.1. Both are in the history up to
  the tag `v2.0.0`.

### How the results are checked

The published code was run under Python 2.7 (numpy 1.9, scipy 0.16, pandas
0.16) on the synthetic workbooks in `tests/fixtures/`, and its output tables
were saved in `tests/golden/`. The test suite requires every value in those
tables to be reproduced, with two exceptions: the published "area strain"
values are compared with the `mean_edge_strain` columns, and the published
volume strain is compared with the absolute value of the current one.
`tests/golden/legacy/make_golden.sh` regenerates the tables with Docker.

The updated area and volume strains are checked against values worked out
by hand for a uniform stretch, a rotation and a cube doubling in size.

The same checks run on every push with GitHub Actions
(`.github/workflows/ci.yml`), together with `ruff` for style.

The browser app's own script (`web/main.py`) runs only in a browser, so the
automated tests do not exercise it. They do cover the functions it calls, and
check that the published files work without the packages that are not loaded
in the browser.

Plots are checked only for running without error. Matplotlib's 3D drawing has
changed since 2015, so images are not pixel-identical to the originals.

## Requirements and installation

Python 3.14 or later. Dependencies (numpy, scipy, pandas 3, matplotlib,
openpyxl, click, Pillow, Textual) are declared in `pyproject.toml` and pinned in
`uv.lock`.

With [uv](https://docs.astral.sh/uv/), from a clone of this repository
(`git clone https://github.com/gauden/tdsm`):

```bash
uv sync
```

```bash
uv run pytest
```

ImageMagick is not needed: animated GIFs are written with Pillow.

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

There are three ways to use TDSM: in the browser with nothing to install, as
an interactive app in the terminal, and as a command for scripts.

### In the browser

**[gauden.github.io/tdsm](https://gauden.github.io/tdsm/)**

The browser app is a static web page that runs the same analysis code inside
the browser tab, using [PyScript](https://pyscript.net). There is no server:
the workbook you choose is read by the page itself and is not uploaded
anywhere.

The page is driven from a menu bar:

| Menu | What it does |
|---|---|
| **File** | Open a workbook (or drop one anywhere on the page), use the bundled example, close the workbook |
| **View** | Summary statistics; the 3D plot and the flat heat map; each result table |
| **Settings** | Strain colours (magenta–green by default, or red–green as in the paper), normalised or raw strain in plots, figures shown in tables, and light, dark or system appearance. Choices are remembered by the browser |
| **Export** | The results workbook (`.xlsx`), the table on screen (`.csv`), the plot on screen (`.png`), a report for Typst (`.zip`), and the citation as BibTeX, RIS, EndNote, CSL JSON or plain text |
| **Help** | Quick Start, the workbook format, how to make a PDF report, how to cite, and about |

A blue and yellow ouroboros circles while Python loads.

#### PDF report with Typst

**Export ▸ Report for Typst (.zip)** saves a report of the open workbook: the
summary of measures, a heat map and a 3D plot of the strain chosen in the
plot settings, and the citation. [Typst](https://typst.app) turns it into a
PDF on your own computer:

1. Unzip the file. It holds `report.typ` and its images.
2. Install Typst, following its
   [installation notes](https://github.com/typst/typst#installation).
3. In the unzipped folder, run the command below. It writes `report.pdf`.

```bash
typst compile report.typ
```

With nothing to install, make a project at [typst.app](https://typst.app),
upload every file from the folder and open `report.typ`. That sends the
report to typst.app, unlike everything else the page does. `report.typ` is
plain text, so its wording and layout can be edited before the PDF is made.

- The first visit downloads the Python runtime and packages, tens of
  megabytes, which the browser then keeps.
- An internet connection is needed to load the page.
- Animated GIFs are not available here; use the terminal app or `tdsm run`.

The page is published to GitHub Pages by `.github/workflows/pages.yml` on
each push to `master`. To run it on your own machine:

```bash
uv run python web/build.py
```

```bash
python3 -m http.server --directory _site
```

Then open `http://localhost:8000`.

### Interactive app

```bash
uv run tdsm
```

![The TDSM app showing summary statistics for a workbook](docs/tui.svg)

Choose a workbook in the list on the left, or start the app on one with
`uv run tdsm tui path/to/points.xlsx`. The analysis runs when the workbook
is opened.

- **Summary** shows, for each main measure, how many values there are, their
  mean, standard deviation, minimum, median and maximum, and a small bar
  chart of how they are spread.
- The other tabs show each result table in full. Arrow keys scroll.
- **Plot** settings on the left choose what the arrows show, where the mesh
  is drawn, how many arrows to draw and how long they are, and whether
  triangles are coloured by strain.
- Nothing is written to disk until you save.

| Key | Action |
|---|---|
| `o` | Type the path of a workbook |
| `s` | Save the results workbook |
| `p` | Show the plot in a window; close the window to return |
| `g` | Save the plot as a rotating GIF |
| `h` | Save a flat heat map of strain as a PNG image |
| `q` | Quit |

The keys work when the cursor is not in a text box; press Tab to leave one.
The buttons on the left do the same things.

### Command for scripts

```bash
uv run tdsm run path/to/points.xlsx
```

This runs the analysis and writes the results workbook. Adding `--quiver`,
`--wireframe` or `--tint` also opens an interactive 3D plot.

```bash
uv run tdsm run path/to/points.xlsx --wireframe --quiver --plot="Before" --masking=100 --scale=5 --quiver_data="means" --anim="BeforeMeans" --no-show
```

| Option | Default | Meaning |
|---|---|---|
| `--quiver` | off | Draw arrows |
| `--quiver_data` | `orig` | What the arrows show: `orig` (displacement relative to the point nearest the origin), `means` (displacement relative to the mean position) or `strains` (normalised x/y/z strain of each triangle) |
| `--wireframe` | off | Draw the triangulation |
| `--plot` | `Before` | Which sheet's coordinates the wireframe uses |
| `--masking` | all | Number of arrows to draw, chosen at random |
| `--seed` | 1234 | Random seed for that choice |
| `--scale` | 1.0 | Arrow length multiplier |
| `--tint` | off | Fill each triangle with a colour for its strain |
| `--tint_data` | `area` | The strain shown by `--tint` and `--heatmap`: `area`, `edge` (mean edge strain) or `volume` |
| `--tint_values` | `normalised` | `normalised` or `raw` values |
| `--palette` | `magenta-green` | `magenta-green` or `red-green` |
| `--heatmap` | none | File name for a flat heat map of strain, saved as a PNG image |
| `--anim` | none | File name for a rotating animated GIF of the plot |
| `--show` / `--no-show` | `--show` | Whether to open the plot in a window. Use `--no-show` with `--anim` to write the GIF without stopping |
| `--dim` | none | Size of the imaged field as `"x, y, z"`, for example `"512, 1024, 20"`. Needed only with `--quiver_data=strains`, where it sets the length of the arrows |

`tdsm path/to/points.xlsx ...`, the form used before version 2.2, still works
and means the same as `tdsm run`.

### From Python

```python
import tdsm

analysis = tdsm.analyse_workbook("path/to/points.xlsx")
analysis.areas.area_strain.describe()
tdsm.write_results(analysis, "results.xlsx")
```

`analysis` holds each table as a pandas DataFrame: `strain`, `shear`,
`lengths`, `edges`, `areas`, `volumes`, `displacement_origin` and
`displacement_mean`. `tdsm.analyse(before, after)` takes two DataFrames
directly.

## Output

For an input `points.xlsx`, everything is written beside it in
`points_output/`:

- `data/points_results.xlsx` — the results workbook
- `img/` — animated GIFs and heat maps

Nothing is written anywhere else, and every run recomputes from the input
workbook.

The results workbook contains copies of the input sheets and these sheets.
Triangles, edges and tetrahedra are labelled by the row numbers of their
cells in the `Before` sheet, counting from 0, and listed in that order.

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

## Strain colours and heat maps

<p align="center">
  <img src="docs/heat_map.png" width="360" alt="Heat map of normalised area strain for the synthetic example workbook">
</p>

In the paper, heat maps of area strain were made in OriginPro from TDSM's
output, with expansion in red and compression in green. TDSM can now draw
them itself, in two forms. Its default colours are magenta for expansion and
green for compression. The example above is from the synthetic test
workbook, not from an experiment.

- **Coloured triangles** in the 3D plot (`--tint`). Each triangle is filled
  with a translucent colour for its strain. Triangles inside the mesh are
  partly hidden by those in front of them.
- **A flat heat map** (`--heatmap`, key `h`, or the Heat map tab in the
  browser). Each triangle contributes its strain at the x, y position of its
  centroid, depth is ignored, and values in between are interpolated
  linearly. The y axis increases upwards, which is the reverse of image
  coordinates.

Things to know when reading them:

- **Which strain.** `area` is the change in triangle area. `edge` is the mean
  edge strain, which is the measure the paper mapped under the name "area
  strain"; see [Changes from the published
  version](#changes-from-the-published-version). `volume` gives each triangle
  the mean volume strain of the one or two tetrahedra it belongs to.
- **Colour scale.** White is no change. The scale is symmetric about zero and
  its ends are set at the 98th percentile of the sizes of the values, so that
  a few extreme triangles do not wash out the rest. Values beyond the ends
  are drawn in the end colours.
- **Colours.** Magenta–green is the default because it can be read with
  red–green colour blindness. Red–green (`--palette=red-green`) matches the
  paper.
- **Undefined values** are left blank.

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

- **Volumes are unsigned.** A tetrahedron that turns inside out between
  `Before` and `After` is not detected; its volume strain is calculated from
  the two absolute volumes.
- **Bounding-box strains and shear depend on orientation.** A rotation of the
  tissue changes them even when no deformation has occurred.
- **Sheet names are fixed** as `Before` and `After`.
- **Only synthetic test data is included.** No workbook from the paper's
  experiments is in the repository.

## Authorship

The published version (tag `published-pnas-2017`) was coded entirely by
Gauden Galea, with tests and specifications by Gabriel L. Galea.

The updated version (1.1.0 onwards) was coded by Claude Fable 5.2, an AI model
made by Anthropic, supervised by Gauden Galea.

## Licence

MIT, from version 2.3.0. See [LICENSE](LICENSE).

Versions up to 2.2.0, including the code published with the paper, were
released under the Modified (3-Clause) BSD licence, and remain available
under it at their tags.
