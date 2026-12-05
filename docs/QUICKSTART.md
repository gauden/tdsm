<p align="center">
  <img src="icon.svg" width="88" alt="TDSM icon">
</p>

# TDSM Quick Start

TDSM measures how a tissue deformed, from the 3D positions of the same cells
before and after an event. This page gets you from a spreadsheet to results
in a few minutes. The [README](../README.md) has the full reference.

## 1. Prepare a workbook

Make one Excel file (`.xlsx`) with two sheets named exactly `Before` and
`After`. Each sheet has a header row and four columns:

| id | x | y | z |
|---|---|---|---|
| 1 | 245.4 | 293.6 | 13.1 |
| 2 | 101.9 | 512.3 | 4.7 |
| … | … | … | … |

- `id` identifies a cell and must be the same for that cell in both sheets.
- Both sheets must list the same ids. The row order does not matter.
- At least five cells are needed, not all in one plane.

No data to hand? Every route below can be tried on the example workbook,
[`tests/fixtures/random.xlsx`](../tests/fixtures/random.xlsx).

## 2. Choose how to run it

### In your browser — nothing to install

Open **[gauden.github.io/tdsm](https://gauden.github.io/tdsm/)**, then choose
your workbook or press **Try the example workbook**.

- The workbook is analysed inside the browser tab. It is not uploaded.
- The first visit takes a little while, as the page downloads Python.
- Use the **View** menu for summary statistics, each result table, a 3D
  plot you can turn and a flat heat map of strain (magenta for expansion,
  green for compression).
- **Export** saves the results workbook, the table or plot on screen, a
  report that [Typst](https://typst.app) turns into a PDF, and the citation
  for your reference manager.
- **Settings** has red–green colours as in the paper, and a dark mode.

### In a terminal — interactive app

You need [uv](https://docs.astral.sh/uv/getting-started/installation/); it
fetches Python 3.14 and everything else.

```bash
uvx --from git+https://github.com/gauden/tdsm tdsm
```

Choose a workbook in the list on the left. Then:

| Key | Action |
|---|---|
| `s` | Save the results workbook |
| `p` | Show the 3D plot in a window |
| `g` | Save the plot as a rotating GIF |
| `h` | Save a heat map of strain as an image |
| `q` | Quit |

### In a script

```bash
uvx --from git+https://github.com/gauden/tdsm tdsm run points.xlsx
```

This writes `points_output/data/points_results.xlsx` beside your workbook.
To save a rotating plot of the mesh and displacement arrows as well:

```bash
uvx --from git+https://github.com/gauden/tdsm tdsm run points.xlsx --quiver --wireframe --anim=overview --no-show
```

For a heat map of strain like those in the paper, in its red and green:

```bash
uvx --from git+https://github.com/gauden/tdsm tdsm run points.xlsx --heatmap=strain_map --tint_data=edge --palette=red-green --no-show
```

### From Python

After `git clone https://github.com/gauden/tdsm` and `uv sync` in the clone:

```python
import tdsm

analysis = tdsm.analyse_workbook("points.xlsx")
print(analysis.areas[["triangles", "area_strain", "norm_area_strain"]].head())
```

## 3. Read the results

The mesh is a 3D Delaunay triangulation of the `Before` positions: cells are
joined into tetrahedra, whose faces are triangles and whose sides are edges.
Each sheet of the results workbook describes one kind of element.

| Sheet | Start with these columns | Meaning |
|---|---|---|
| `Areas` | `area_strain`, `norm_area_strain` | Change in each triangle's area, as a fraction of its area before |
| `Volumes` | `volume_strain`, `norm_volume_strain` | Change in each tetrahedron's volume; negative means it shrank |
| `Edges` | `euclidean_strain` | Change in the distance between two neighbouring cells |
| `Strain` | `norm_x_strain`, `norm_y_strain`, `norm_z_strain` | Stretch along each axis of the image |
| `Displacement_Mean` | `x_displacement`, `y_displacement`, `z_displacement` | How far each cell moved, relative to the tissue's mean position |

- A strain of `0.1` is a 10% increase; `-0.1` is a 10% decrease.
- `norm_` columns average a value over an element and its immediate
  neighbours, which smooths out noise from single cells.
- Triangles, edges and tetrahedra are labelled by the row numbers of their
  cells in the `Before` sheet, counting from 0. `(0, 3, 9)` is the triangle
  joining the first, fourth and tenth cells.
- The area, volume and edge measures are unaffected if the tissue rotates
  between the two images. The `Strain` and `Shear` sheets are not, so
  register the two image stacks first.

## If something goes wrong

| Message | What to do |
|---|---|
| "has no sheet named Before or After" | Rename the two sheets to exactly `Before` and `After` |
| "columns B to D must be headed x, y and z" | Put `x`, `y`, `z` in the header row of columns B to D |
| "Sheets Before and After list different cell ids" | Make sure every id appears in both sheets |
| "has empty cells" | Fill or remove rows with missing values |
| "could not be triangulated" | You need at least five cells that are not all in one plane |

## Citing

If you use TDSM, please cite:

> Galea GL, Cho Y-J, Galea G, et al. Biomechanical coupling facilitates spinal neural tube closure in mouse embryos. *Proc Natl Acad Sci U S A* 2017; 114: E5177–86.
> [doi:10.1073/pnas.1700934114](https://doi.org/10.1073/pnas.1700934114)

A BibTeX entry is in the [README](../README.md#how-to-cite).
