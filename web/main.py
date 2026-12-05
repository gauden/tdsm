"""Glue between the page and the tdsm package. Runs in the browser."""

import json
import zipfile
from pathlib import Path

from pyscript import document, fetch, when, window
from pyscript.ffi import to_js

import tdsm
from tdsm import web
from tdsm.geometry import PlotOptions
from tdsm.summary import summarise

state = {"analysis": None, "name": "", "tab": "Summary"}


def element(element_id):
    return document.getElementById(element_id)


def set_status(text, problem=False):
    status = element("status")
    status.textContent = text
    status.className = "problem" if problem else ""


# ----- opening a workbook


def analyse(name, data):
    """Analyse the bytes of a workbook and show the results."""
    path = Path("/tmp") / name
    path.write_bytes(data)
    try:
        analysis = tdsm.analyse_workbook(path)
    except (tdsm.WorkbookError, ValueError, OSError, zipfile.BadZipFile) as error:
        state["analysis"] = None
        element("results").hidden = True
        set_status(f"{name} could not be analysed. {error}", problem=True)
        return
    state["analysis"], state["name"] = analysis, name
    set_status(f"Analysed {name}.")
    element("name").textContent = name
    element("headline").textContent = web.headline(analysis)
    element("results").hidden = False
    show_tab(state["tab"])


@when("change", "#file")
async def file_chosen(event):
    chosen = event.target.files.item(0)
    if chosen:
        set_status(f"Analysing {chosen.name}…")
        analyse(chosen.name, (await chosen.arrayBuffer()).to_bytes())


@when("click", "#example")
async def example_chosen(event):
    element("file").value = ""  # forget any file chosen earlier
    set_status("Analysing the example workbook…")
    analyse("example.xlsx", bytes(await fetch("example.xlsx").bytearray()))


# ----- showing results

TABS = ["Summary", "Plot", *web.TABLES]


def build_tabs():
    tabs = element("tabs")
    for title in TABS:
        button = document.createElement("button")
        button.type = "button"
        button.textContent = title
        button.dataset.tab = title
        tabs.append(button)


@when("click", "#tabs")
def tab_clicked(event):
    title = event.target.dataset.tab  # absent when the gap between tabs is clicked
    if title:
        show_tab(title)


def show_tab(title):
    state["tab"] = title
    for button in document.querySelectorAll("#tabs button"):
        button.setAttribute("aria-current", str(button.dataset.tab == title).lower())
    analysis = state["analysis"]
    element("view-plot").hidden = title != "Plot"
    element("view-table").hidden = title == "Plot"
    if title == "Plot":
        draw()
    elif title == "Summary":
        element("view-table").innerHTML = web.table_html(summarise(analysis))
    else:
        attribute = web.TABLES[title]
        element("view-table").innerHTML = web.table_html(
            getattr(analysis, attribute), index=attribute.startswith("displacement")
        )


# ----- the plot


def plot_options():
    """Read the plot settings. Raises ValueError with a message for the user."""
    arrows, sheet = element("arrows").value, element("sheet").value
    masking, scale = element("masking").value, element("scale").value
    field = element("field").value.strip()
    if arrows == "none" and sheet == "none":
        raise ValueError("Choose arrows, a mesh, or both.")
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
        sheet="Before" if sheet == "none" else sheet,
        quiver=arrows != "none",
        quiver_data="orig" if arrows == "none" else arrows,
        masking=int(float(masking)) if masking else None,
        scale=float(scale) if scale else 1.0,
        wireframe=sheet != "none",
        field=parts,
    )


@when("change", "#plot-options")
def options_changed(event):
    draw()


def draw():
    problem = element("plot-problem")
    try:
        options = plot_options()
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
    figure = window.JSON.parse(
        json.dumps(web.plotly_figure(state["analysis"], options))
    )
    config = to_js({"responsive": True, "displaylogo": False})
    window.Plotly.react("plot", figure.data, figure.layout, config)


@when("submit", "#plot-options")
def no_submit(event):
    event.preventDefault()


# ----- downloading


@when("click", "#download")
def download(event):
    data = web.results_bytes(state["analysis"])
    kind = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    blob = window.Blob.new(to_js([to_js(data)]), to_js({"type": kind}))
    link = document.createElement("a")
    link.href = window.URL.createObjectURL(blob)
    link.download = f"{Path(state['name']).stem}_results.xlsx"
    link.click()
    window.URL.revokeObjectURL(link.href)


build_tabs()
element("file").disabled = False
element("example").disabled = False
element("version").textContent = f"TDSM {web.VERSION}."
set_status("Ready. Choose a workbook, or try the example.")
