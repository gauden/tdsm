# Changelog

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
