"""The article to cite when TDSM is used, in the common reference formats."""

import json

AUTHORS = [
    ("Galea", "Gabriel L."),
    ("Cho", "Young-June"),
    ("Galea", "Gauden"),
    ("Molè", "Matteo A."),
    ("Rolo", "Ana"),
    ("Savery", "Dawn"),
    ("Moulding", "Dale"),
    ("Culshaw", "Lucy H."),
    ("Nikolopoulou", "Evanthia"),
    ("Greene", "Nicholas D. E."),
    ("Copp", "Andrew J."),
]
TITLE = "Biomechanical coupling facilitates spinal neural tube closure in mouse embryos"
JOURNAL = (
    "Proceedings of the National Academy of Sciences of the United States of America"
)
JOURNAL_SHORT = "Proc Natl Acad Sci U S A"
YEAR, MONTH = 2017, 6
VOLUME, ISSUE = "114", "26"
FIRST_PAGE, LAST_PAGE = "E5177", "E5186"
ISSN = "1091-6490"
DOI = "10.1073/pnas.1700934114"
URL = f"https://doi.org/{DOI}"
KEY = "galeaBiomechanicalCouplingFacilitates2017"

PLAIN = (
    f"Galea GL, Cho Y-J, Galea G, et al. {TITLE}. {JOURNAL_SHORT} {YEAR}; "
    f"{VOLUME}: {FIRST_PAGE}–86."
)


def bibtex() -> str:
    authors = " and ".join(f"{family}, {given}" for family, given in AUTHORS)
    return f"""@article{{{KEY},
  title   = {{{TITLE}}},
  author  = {{{authors}}},
  journal = {{{JOURNAL}}},
  year    = {{{YEAR}}},
  month   = jun,
  volume  = {{{VOLUME}}},
  number  = {{{ISSUE}}},
  pages   = {{{FIRST_PAGE}--{LAST_PAGE}}},
  issn    = {{{ISSN}}},
  doi     = {{{DOI}}},
}}
"""


def ris() -> str:
    """RIS, read by Zotero, Mendeley, EndNote, RefWorks and others."""
    lines = ["TY  - JOUR"]
    lines += [f"AU  - {family}, {given}" for family, given in AUTHORS]
    lines += [
        f"TI  - {TITLE}",
        f"JO  - {JOURNAL}",
        f"J2  - {JOURNAL_SHORT}",
        f"PY  - {YEAR}",
        f"DA  - {YEAR}/{MONTH:02d}//",
        f"VL  - {VOLUME}",
        f"IS  - {ISSUE}",
        f"SP  - {FIRST_PAGE}",
        f"EP  - {LAST_PAGE}",
        f"SN  - {ISSN}",
        f"DO  - {DOI}",
        f"UR  - {URL}",
        "ER  - ",
    ]
    return "\r\n".join(lines) + "\r\n"


def endnote() -> str:
    """EndNote's tagged import format (.enw)."""
    lines = ["%0 Journal Article"]
    lines += [f"%A {family}, {given}" for family, given in AUTHORS]
    lines += [
        f"%T {TITLE}",
        f"%J {JOURNAL}",
        f"%D {YEAR}",
        f"%V {VOLUME}",
        f"%N {ISSUE}",
        f"%P {FIRST_PAGE}-{LAST_PAGE}",
        f"%@ {ISSN}",
        f"%R {DOI}",
        f"%U {URL}",
    ]
    return "\n".join(lines) + "\n"


def csl_json() -> str:
    """CSL JSON, read by Zotero, Mendeley, pandoc and Typst's Hayagriva."""
    item = {
        "id": KEY,
        "type": "article-journal",
        "title": TITLE,
        "author": [{"family": family, "given": given} for family, given in AUTHORS],
        "container-title": JOURNAL,
        "container-title-short": JOURNAL_SHORT,
        "issued": {"date-parts": [[YEAR, MONTH]]},
        "volume": VOLUME,
        "issue": ISSUE,
        "page": f"{FIRST_PAGE}-{LAST_PAGE}",
        "ISSN": ISSN,
        "DOI": DOI,
        "URL": URL,
    }
    return json.dumps([item], indent=2, ensure_ascii=False) + "\n"


def plain() -> str:
    return f"{PLAIN} doi:{DOI}\n"


# name of the format -> (file name, media type, function giving the text)
FORMATS = {
    "bibtex": ("tdsm_citation.bib", "application/x-bibtex", bibtex),
    "ris": ("tdsm_citation.ris", "application/x-research-info-systems", ris),
    "endnote": ("tdsm_citation.enw", "application/x-endnote-refer", endnote),
    "csl": ("tdsm_citation.json", "application/vnd.citationstyles.csl+json", csl_json),
    "text": ("tdsm_citation.txt", "text/plain", plain),
}


def export(name: str) -> tuple[str, str, bytes]:
    """File name, media type and content of the citation in one format."""
    filename, kind, make = FORMATS[name]
    return filename, kind, make().encode("utf-8")
