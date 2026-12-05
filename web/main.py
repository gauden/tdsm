"""Glue between the page and the tdsm package. Runs in the browser.

menu.js owns the menu bar and the settings; it calls `run` here with the name
of each action that needs Python.
"""

import base64
import json
import zipfile
from pathlib import Path

from pyscript import document, fetch, when, window
from pyscript.ffi import create_proxy, to_js

import tdsm
from tdsm import citation, web
from tdsm.geometry import PlotOptions
from tdsm.summary import summarise

PLOTS = {"Plot": "3D plot", "Heat map": "Heat map"}
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

state = {"analysis": None, "name": "", "view": "Summary"}
menu = window.tdsm


def element(element_id):
    return document.getElementById(element_id)


def set_status(text, problem=False):
    status = element("status")
    status.textContent = text
    status.className = "problem" if problem else ""


def setting(name):
    return getattr(menu.settings, name)


def stem():
    return Path(state["name"]).stem


# ----- opening and closing a workbook


def analyse(name, data):
    """Analyse the bytes of a workbook and show the results."""
    path = Path("/tmp") / name
    path.write_bytes(data)
    try:
        analysis = tdsm.analyse_workbook(path)
    except (tdsm.WorkbookError, ValueError, OSError, zipfile.BadZipFile) as error:
        close()
        set_status(f"{name} could not be analysed. {error}", problem=True)
        return
    state["analysis"], state["name"] = analysis, name
    set_status(f"Analysed {name}.")
    element("name").textContent = name
    element("headline").textContent = web.headline(analysis)
    element("welcome").hidden = True
    element("results").hidden = False
    menu.setState(to_js({"workbook": True}))
    show(state["view"])


def close():
    state["analysis"], state["name"] = None, ""
    element("results").hidden = True
    element("welcome").hidden = False
    element("file").value = ""
    menu.setState(to_js({"workbook": False, "table": False, "plot": False}))
    menu.setChecked("view", "")
    set_status("Ready. Open a workbook from the File menu.")


@when("change", "#file")
async def file_chosen(event):
    chosen = event.target.files.item(0)
    if chosen:
        set_status(f"Analysing {chosen.name}…")
        analyse(chosen.name, (await chosen.arrayBuffer()).to_bytes())


# ----- views


def frame_for(view):
    """The table behind a view, and whether its index is a column of it."""
    if view == "Summary":
        return summarise(state["analysis"]), False
    attribute = web.TABLES[view]
    return getattr(state["analysis"], attribute), attribute.startswith("displacement")


def show(view):
    state["view"] = view
    plotting = view in PLOTS
    menu.setChecked("view", f"view:{view}")
    menu.setState(to_js({"table": not plotting, "plot": plotting}))
    element("view-title").textContent = f"— {PLOTS.get(view, view)}"
    element("view-plot").hidden = not plotting
    element("view-table").hidden = plotting
    if plotting:
        # the heat map uses only the strain and the positions
        for name in ("tint", "wireframe", "arrows", "masking", "scale", "field"):
            element(name).parentElement.hidden = view == "Heat map"
        draw()
    else:
        frame, index = frame_for(view)
        element("view-table").innerHTML = web.table_html(
            frame, index=index, digits=int(setting("digits"))
        )


def colours():
    """The settings that the 3D plot and the heat map share."""
    return {
        "sheet": element("sheet").value,
        "tint_data": element("measure").value,
        "tint_normalised": setting("values") == "normalised",
        "palette": setting("palette"),
    }


def plot_options():
    """Read the 3D plot settings. Raises ValueError with a message for the user."""
    arrows = element("arrows").value
    tint, wireframe = element("tint").checked, element("wireframe").checked
    masking, scale = element("masking").value, element("scale").value
    field = element("field").value.strip()
    if arrows == "none" and not wireframe and not tint:
        raise ValueError("Choose arrows, the mesh or coloured triangles.")
    parts = None
    if field:
        try:
            parts = tuple(float(part) for part in field.split(","))
        except ValueError:
            parts = ()
        if len(parts) != 3:
            raise ValueError(
                'The field size must be three numbers, such as "512, 1024, 20".'
            )
    if arrows == "strains" and parts is None:
        raise ValueError("Enter the field size to draw strain arrows.")
    return PlotOptions(
        quiver=arrows != "none",
        quiver_data="orig" if arrows == "none" else arrows,
        masking=int(float(masking)) if masking else None,
        scale=float(scale) if scale else 1.0,
        wireframe=wireframe,
        field=parts,
        tint=tint,
        **colours(),
    )


def as_js(figure):
    return window.JSON.parse(json.dumps(figure))


def draw():
    problem = element("plot-problem")
    try:
        if state["view"] == "Heat map":
            figure = web.plotly_heat_map(state["analysis"], PlotOptions(**colours()))
        else:
            figure = web.plotly_figure(state["analysis"], plot_options())
    except ValueError as error:
        problem.textContent = str(error)
        problem.hidden = False
        return
    if not hasattr(window, "Plotly"):
        problem.textContent = (
            "The plotting library could not be loaded. Check the internet "
            "connection and reload the page. The tables are not affected."
        )
        problem.hidden = False
        return
    problem.hidden = True
    figure = as_js(figure)
    config = to_js({"responsive": True, "displaylogo": False})
    window.Plotly.react("plot", figure.data, figure.layout, config)


@when("change", "#plot-options")
def options_changed(event):
    draw()


@when("submit", "#plot-options")
def no_submit(event):
    event.preventDefault()


# ----- exporting


def download(data, filename, kind):
    blob = window.Blob.new(to_js([to_js(data)]), to_js({"type": kind}))
    link = document.createElement("a")
    link.href = window.URL.createObjectURL(blob)
    link.download = filename
    link.click()
    window.URL.revokeObjectURL(link.href)
    set_status(f"Saved {filename}.")


async def picture(figure, width, height):
    """A PNG of a Plotly figure, without showing it."""
    figure = {**figure, "layout": {**figure["layout"], "paper_bgcolor": "#ffffff"}}
    size = to_js({"format": "png", "width": width, "height": height, "scale": 2})
    url = await window.Plotly.toImage(as_js(figure), size)
    return base64.b64decode(str(url).split(",", 1)[1])


async def export_report():
    analysis = state["analysis"]
    options = PlotOptions(tint=True, wireframe=True, **colours())
    images = {}
    set_status("Drawing the figures for the report…")
    try:
        flat = web.plotly_heat_map(analysis, options)
        solid = web.plotly_figure(analysis, options)
        images["heat_map.png"] = (
            "Strain over the x-y plane, interpolated between triangle centroids.",
            await picture(flat, 800, 700),
        )
        images["mesh.png"] = (
            "The mesh, with each triangle coloured by its strain.",
            await picture(solid, 900, 700),
        )
    except Exception:  # the report is still useful without its figures
        images = {}
    data = web.report_zip(
        analysis,
        name=state["name"],
        options=options,
        images=images,
        digits=int(setting("digits")),
    )
    download(data, f"{stem()}_report.zip", "application/zip")
    if not images:
        set_status(
            f"Saved {stem()}_report.zip without figures: they could not be drawn.",
            problem=True,
        )


async def run(action):
    """Carry out a menu action. Called by menu.js."""
    kind, _, name = str(action).partition(":")
    if action == "file:example":
        set_status("Analysing the example workbook…")
        analyse("example.xlsx", bytes(await fetch("example.xlsx").bytearray()))
    elif action == "file:close":
        close()
    elif kind == "cite":
        filename, media_type, content = citation.export(name)
        download(content, filename, media_type)
    elif state["analysis"] is None:
        return
    elif kind == "view":
        show(name)
    elif action == "settings":
        show(state["view"])
    elif action == "export:xlsx":
        download(web.results_bytes(state["analysis"]), f"{stem()}_results.xlsx", XLSX)
    elif action == "export:csv":
        frame, index = frame_for(state["view"])
        label = (
            state["view"].lower().replace(" ", "_").replace("(", "").replace(")", "")
        )
        download(web.table_csv(frame, index=index), f"{stem()}_{label}.csv", "text/csv")
    elif action == "export:png":
        label = "heat_map" if state["view"] == "Heat map" else "plot"
        options = to_js({"format": "png", "filename": f"{stem()}_{label}", "scale": 2})
        window.Plotly.downloadImage(element("plot"), options)
        set_status(f"Saved {stem()}_{label}.png.")
    elif action == "export:typst":
        await export_report()


element("version").textContent = f"Version {web.VERSION}."
menu.run = create_proxy(run)
menu.setState(to_js({"python": True}))
element("loading").hidden = True
set_status("Ready. Open a workbook from the File menu.")
