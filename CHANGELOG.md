# Changelog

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
