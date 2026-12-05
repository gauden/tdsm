# Changelog

## 2.4.0

Strain shown in colour, as in the paper's figures, and a menu bar, reports
and citation export in the browser app. No computed value changes.

- **Coloured triangles.** `--tint` fills each triangle of the 3D plot with a
  colour for its strain: red for expansion, green for compression, white for
  no change, with a colour key.
- **Flat heat map.** `--heatmap NAME` saves a map of strain over the x-y
  plane as a PNG image, interpolated between triangle centroids.
- `--tint_data` chooses area strain, mean edge strain or volume strain;
  `--tint_values` chooses normalised or raw values; `--palette` chooses
  magenta–green (the default) or red–green (as in the paper).
- The terminal app has the same settings and an `h` key to save a heat map.
- **The browser app has a menu bar** in place of its tabs: File, View,
  Settings, Export and Help.
- **Settings**, remembered by the browser: strain colours, normalised or raw
  strain, figures shown in tables, and light, dark or system appearance.
- **Export**: the table on screen as CSV and the plot on screen as PNG, as
  well as the results workbook.
- **Report for Typst**: a zip of `report.typ` and its figures, which
  `typst compile report.typ` turns into a PDF.
- **Citation export** as BibTeX, RIS, EndNote, CSL JSON or plain text.
- A workbook can be dropped anywhere on the page, and a blue and yellow
  ouroboros circles while Python loads.
- New modules `tdsm.report` and `tdsm.citation`.
- `tdsm.geometry` gains `triangle_values`, `colour_limit` and `heat_map`;
  `tdsm.plotting` gains `draw_heat_map` and `save_image`.

## 2.3.1

Documentation only.

- The README, Quick Start and browser app now ask that use of TDSM be cited,
  with the full reference; the README gives a BibTeX entry, and
  `CITATION.cff` is added.
- The README states who wrote the published and the updated versions.
- The browser app is published on each push to `master`; GitHub Pages does
  not accept deployments from tags.

## 2.3.0

A browser app. No computed value changes.

- `web/` holds a static page that runs the analysis in the browser with
  PyScript: choose a workbook, read summary statistics and every result
  table, turn an interactive 3D plot of the mesh and arrows, and download
  the results workbook. Nothing is uploaded; there is no server.
- `web/build.py` assembles the site, and `.github/workflows/pages.yml`
  publishes it to GitHub Pages.
- `tdsm.web` provides what the page shows as plain data (a Plotly figure,
  HTML tables, the results workbook as bytes).
- Plot settings and geometry moved to `tdsm.geometry`, which does not need
  Matplotlib.
- `write_results` also accepts an open binary file.
- A file that is not an Excel workbook is reported as such, in place of a
  message about file formats and engines.
- **Licence changed to MIT.** Earlier versions remain under the Modified BSD
  licence at their tags.
- Added a Quick Start page (`docs/QUICKSTART.md`) and an icon
  (`docs/icon.svg`), used in the README and the browser app.

## 2.2.0

An interactive terminal app. No computed value changes.

- `tdsm` with no arguments, or `tdsm tui [SOURCE]`, opens an app built with
  Textual: choose a workbook, read summary statistics and every result
  table, set up a plot, and save the results workbook or a GIF.
- The scriptable command is now `tdsm run SOURCE ...`. The earlier form,
  `tdsm SOURCE ...`, still works.
- `tdsm run` gains `--no-show`, which draws and saves a plot without opening
  a window, and `tdsm --version`.
- `tdsm.summary.summarise(analysis)` gives the summary statistics as a
  DataFrame.
- `tdsm.plotting.geometry` returns the arrows and mesh lines of a plot
  separately from drawing them, and plot settings are held in `PlotOptions`.
- New dependency: Textual.

## 2.1.0

The code was reorganised and simplified. No computed value changes.

- The analysis is split into small modules (`mesh`, `measures`, `workbook`,
  `analysis`, `plotting`, `cli`) and can be used from Python:
  `tdsm.analyse_workbook(path)`.
- Neighbour averages are computed with sparse matrices instead of a search
  per triangle; the test suite runs about six times faster.
- **No cache.** Every run recomputes from the input workbook, so a changed
  input can no longer give stale results. `.cache` and `.cache-v2` folders
  left by earlier versions can be deleted.
- **No settings file.** `~/.tdsm/config.json` is no longer written or read,
  and can be deleted. An input file is no longer searched for in a
  remembered folder.
- `--dim` is optional. It is needed only with `--quiver_data=strains`.
- Removed `--neighbour` and `--hilite`, which had no effect.
- Animation frames are no longer saved as separate PNG files.
- Rows of the triangle, edge and tetrahedron tables are in order of vertex
  index, and their `idx` column is the row number.
- The choice of arrows made by `--masking` differs from earlier versions for
  the same `--seed`.
- Input problems are reported as a one-line message: a missing `Before` or
  `After` sheet, wrong column headings, empty cells, repeated or mismatched
  ids, non-numeric coordinates, and points that cannot be triangulated.
- Sheets other than `Before` and `After` are ignored.
- Removed `termui.py` and `prototypes/`, which were not part of the tool.
- Added type hints, `ruff` configuration and a GitHub Actions workflow.

## 2.0.0

Two results change. Everything else is identical to 1.1.0.

- **Area strain** is now (after area − before area) / before area, as defined
  in the paper's SI. The `Areas` sheet gains `After`, and `area_strain` and
  `norm_area_strain` hold the new measure.
- The measure that 1.x reported as area strain, the mean strain of a
  triangle's three edges, is kept unchanged under the names
  `mean_edge_strain` and `norm_mean_edge_strain`.
- **Volume strain is signed**: negative where a tetrahedron has shrunk.
  Normalised volume strain averages the signed values.
- The before-area column of the `Areas` sheet is renamed from `areas` to
  `Before`.
- The cache folder is now `.cache-v2`, so tables cached by 1.x are not
  reused. Old `.cache` folders can be deleted.

## 1.1.0

Port of the published code to Python 3.14 and pandas 3. Computed values are
unchanged, and are tested against output from the published version.

- Runs on Python 3.14+ with current numpy, scipy, pandas and matplotlib.
- Installable package with a `tdsm` command (`uv run tdsm ...`); the modules
  now live in `src/tdsm/`.
- Animated GIFs are written with Pillow from PNG frames. ImageMagick and Wand
  are no longer required.
- Results are no longer converted to text in memory when the workbook is
  saved.
- The row order of triangle, edge and tetrahedron tables is now the same on
  every run. In the published version it varied with Python 2's dictionary
  ordering.
- Added a test suite, synthetic fixture workbooks and reference outputs from
  the published version.

## 1.0.0 — `published-pnas-2017`

The code as published in Datasets S1–S5 of Galea et al., PNAS 2017
(doi:10.1073/pnas.1700934114). Python 2.7.
