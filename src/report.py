"""
PDF test reports (A4 landscape).

  Bericht_<Modus>.pdf  German, internal: sheet names, file name,
                       detailed remarks
  Report_<Modus>.pdf   English, for customers: "Sample n" only,
                       no internal names
"""

import textwrap
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

from src import theme  # noqa: E402
from src.config import TestParameters  # noqa: E402
from src.exporter import draw_cycle  # noqa: E402


A4_LANDSCAPE = (11.69, 8.27)

ROWS_FIRST_PAGE = 10
ROWS_PER_PAGE = 22


@dataclass
class SampleResult:
    """Everything known about one evaluated worksheet."""

    sheet_name: str
    number: int

    L1: float | None = None
    F1: float | None = None
    L2: float | None = None
    F2: float | None = None
    Fmax: float | None = None
    Fmin: float | None = None
    force_span: float | None = None
    l1_ok: bool | None = None
    f2_ok: bool | None = None

    # Distance range of the mean curve ("Messbereich") [mm]
    range_min: float | None = None
    range_max: float | None = None

    # Evaluation stopped: "cycle" = no usable load cycle,
    # "l1l2" = mean curve never reaches F1
    error_kind: str | None = None
    error: str | None = None

    # Values exist but may be wrong (e.g. L2 outside measured range)
    warnings_de: list[str] = field(default_factory=list)
    warnings_en: list[str] = field(default_factory=list)

    mean_curve: pd.DataFrame | None = field(default=None, repr=False)

    @property
    def verdict(self) -> bool | None:
        """True = i. O., False = n. i. O., None = cannot be decided."""
        if self.error_kind is not None:
            return False
        if self.l1_ok is False or self.f2_ok is False:
            return False
        if self.l1_ok and self.f2_ok:
            return True
        return None

    @property
    def passed(self) -> bool:
        return self.verdict is True

    @property
    def flagged(self) -> bool:
        return bool(self.warnings_de)

    @property
    def l1_point(self) -> tuple[float, float] | None:
        return None if self.L1 is None else (self.L1, self.F1)

    @property
    def l2_point(self) -> tuple[float, float | None] | None:
        """(L2, F2); F2 is None if L2 lies outside the measured range."""
        return None if self.L2 is None else (self.L2, self.F2)


TEXTS = {
    "de": {
        "file": "Bericht",
        "title": "Prüfbericht",
        "subtitle": "Auswertung Kraft-Weg-Messung · Modus {mode}",
        "date": "Erstellt am",
        "date_format": "%d.%m.%Y %H:%M",
        "source": "Messdatei",
        "parameters": "Prüfparameter",
        "f1": "Prüfkraft F1",
        "dl": "Wegdifferenz L1 − L2",
        "l1_limit": "Prüfgrenze L1",
        "f2_limit": "Prüfgrenze F2",
        "samples": "Proben",
        "pass": "i. O.",
        "fail": "n. i. O.",
        "check": "prüfen",
        "method_title": "Auswertungsmethode",
        "method": (
            "Ausgewertet wird jeweils der letzte Lastzyklus. Belastungs- und "
            "Entlastungskurve werden gemittelt (Mittelwertkurve). L1 ist der "
            "größte Weg, bei dem die Mittelwertkurve die Prüfkraft F1 "
            "erreicht.\nL2 = L1 − Wegdifferenz, F2 = Kraft der "
            "Mittelwertkurve bei L2. Eine Probe ist i. O., wenn L1 und F2 "
            "innerhalb ihrer Prüfgrenzen liegen (Grenzen eingeschlossen).\n"
            "Liegt L2 unter dem tiefsten Messpunkt, ist F2 nicht bestimmbar: "
            "Ergebnis „prüfen“ (bzw. n. i. O., wenn L1 schon außerhalb liegt)."
        ),
        "table_title": "Ergebnisse",
        "table_continued": "Ergebnisse (Fortsetzung)",
        "columns": [
            "Blatt", "Nr.", "L1 [mm]", "L2 [mm]", "F2 [N]", "Fmax [N]",
            "Fmin [N]", "Fmax−Fmin [N]", "Prüfung L1", "Prüfung F2",
            "Ergebnis",
        ],
        "remarks": "Bemerkungen und Hinweise (* = Werte möglicherweise falsch)",
        "error_cycle": "Kein auswertbarer Lastzyklus.",
        "error_l1l2": "Auswertung L1/L2 nicht möglich.",
        "page": "Seite {page} von {pages}",
        "footer": "Auswertung 18651 / 18653",
        "plot_title": "{name}",
        "plot_summary": "L1 = {L1} mm  ({l1})     F2 = {F2}  ({f2})     Ergebnis: {result}",
        "f2_none": "nicht bestimmbar",
        "decimal": ",",
    },
    "en": {
        "file": "Report",
        "title": "Test Report",
        "subtitle": "Force-distance measurement evaluation · Test {mode}",
        "date": "Date",
        "date_format": "%Y-%m-%d %H:%M",
        "source": None,  # no internal file names in customer reports
        "parameters": "Test parameters",
        "f1": "Test force F1",
        "dl": "Distance L1 − L2",
        "l1_limit": "Limit L1",
        "f2_limit": "Limit F2",
        "samples": "Samples",
        "pass": "Pass",
        "fail": "Fail",
        "check": "Inconclusive",
        "method_title": "Evaluation method",
        "method": (
            "The last load cycle of each sample is evaluated. Loading and "
            "unloading curve are averaged (mean curve). L1 is the largest "
            "distance at which the mean curve reaches the test force F1.\n"
            "L2 = L1 − distance, F2 = force of the mean curve at L2. A "
            "sample passes if L1 and F2 are within their limits (limits "
            "included).\nIf L2 lies below the lowest measured point, F2 "
            "cannot be determined: result „Inconclusive“ (or Fail if L1 "
            "is already out of limits)."
        ),
        "table_title": "Results",
        "table_continued": "Results (continued)",
        "columns": [
            "Sample", "L1 [mm]", "L2 [mm]", "F2 [N]", "Fmax [N]",
            "Fmin [N]", "Fmax−Fmin [N]", "L1 check", "F2 check", "Result",
        ],
        "remarks": "Remarks and notes (* = values possibly wrong)",
        "error_cycle": "No evaluable load cycle found.",
        "error_l1l2": "Evaluation not possible: the mean curve does not reach F1.",
        "page": "Page {page} of {pages}",
        "footer": "Force-distance evaluation",
        "plot_title": "Sample {number}",
        "plot_summary": "L1 = {L1} mm  ({l1})     F2 = {F2}  ({f2})     Result: {result}",
        "f2_none": "not determinable",
        "decimal": ".",
    },
}


# ============================================================
# Formatting helpers
# ============================================================

def _number(value: float | None, decimals: int, texts: dict) -> str:
    if value is None:
        return "–"
    return f"{value:.{decimals}f}".replace(".", texts["decimal"])


def _short(value: float, texts: dict) -> str:
    return f"{value:g}".replace(".", texts["decimal"])


def _verdict(ok: bool | None, texts: dict) -> str:
    if ok is None:
        return "–"
    return texts["pass"] if ok else texts["fail"]


def _result(sample: SampleResult, texts: dict) -> str:
    verdict = sample.verdict
    if verdict is None:
        return texts["check"]
    return texts["pass"] if verdict else texts["fail"]


def _notes(sample: SampleResult, language: str, texts: dict) -> list[str]:
    """Error message and warnings of one sample."""

    notes = []
    if sample.error_kind is not None:
        if language == "de" and sample.error:
            notes.append(sample.error)
        else:
            notes.append(texts[f"error_{sample.error_kind}"])
    notes += sample.warnings_de if language == "de" else sample.warnings_en
    return notes


def _sample_name(sample: SampleResult, language: str) -> str:
    name = sample.sheet_name if language == "de" else f"Sample {sample.number}"
    return f"{name} *" if sample.flagged else name


# ============================================================
# Page elements
# ============================================================

def _header(fig, texts: dict, mode: str, small: bool = False) -> None:
    height = 0.075 if small else 0.12
    fig.add_artist(
        Rectangle(
            (0, 1 - height), 1, height,
            transform=fig.transFigure, color=theme.ACCENT, zorder=0,
        )
    )
    if small:
        fig.text(
            0.04, 1 - height / 2,
            f"{texts['title']} · {texts['subtitle'].format(mode=mode)}",
            color="white", fontsize=12, fontweight="bold", va="center",
        )
    else:
        fig.text(
            0.04, 0.945, texts["title"],
            color="white", fontsize=22, fontweight="bold", va="center",
        )
        fig.text(
            0.04, 0.902, texts["subtitle"].format(mode=mode),
            color="#CFE3F1", fontsize=11, va="center",
        )


def _footer(fig, texts: dict, page: int, pages: int) -> None:
    fig.add_artist(
        Rectangle(
            (0.04, 0.045), 0.92, 0.0012,
            transform=fig.transFigure, color=theme.BORDER,
        )
    )
    fig.text(0.04, 0.025, texts["footer"], fontsize=8, color=theme.MUTED)
    fig.text(
        0.96, 0.025, texts["page"].format(page=page, pages=pages),
        fontsize=8, color=theme.MUTED, ha="right",
    )


def _tile(fig, x, y, w, h, number, label, colour, background) -> None:
    fig.add_artist(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0,rounding_size=0.012",
            transform=fig.transFigure,
            facecolor=background, edgecolor="none",
        )
    )
    fig.text(
        x + w / 2, y + h * 0.60, str(number),
        ha="center", va="center", fontsize=22, fontweight="bold",
        color=colour,
    )
    fig.text(
        x + w / 2, y + h * 0.22, label,
        ha="center", va="center", fontsize=9, color=colour,
    )


def _overview(fig, texts, params, samples, source, created) -> float:
    """Info, parameters, counters and method. Returns lower y edge."""

    # Left column: date, source, parameters
    lines = [(texts["date"], created.strftime(texts["date_format"]))]
    if texts["source"] and source is not None:
        lines.append((texts["source"], source.name))
    lines += [
        (texts["f1"], f"{_short(params.target_force, texts)} N"),
        (texts["dl"], f"{_short(params.height_difference, texts)} mm"),
        (
            texts["l1_limit"],
            f"{_short(params.l1_nominal, texts)} ± "
            f"{_short(params.l1_tolerance, texts)} mm",
        ),
        (
            texts["f2_limit"],
            f"{_short(params.f2_nominal, texts)} ± "
            f"{_short(params.f2_tolerance, texts)} N",
        ),
    ]

    fig.text(
        0.04, 0.83, texts["parameters"],
        fontsize=11, fontweight="bold", color=theme.TEXT,
    )
    y = 0.795
    for label, value in lines:
        fig.text(0.04, y, label, fontsize=9.5, color=theme.MUTED)
        fig.text(0.22, y, value, fontsize=9.5, color=theme.TEXT)
        y -= 0.03

    # Right column: counters
    verdicts = [sample.verdict for sample in samples]
    tiles = [
        (len(samples), texts["samples"], theme.ACCENT, theme.ACCENT_LIGHT),
        (verdicts.count(True), texts["pass"], theme.OK, theme.OK_LIGHT),
        (verdicts.count(False), texts["fail"], theme.NOT_OK, theme.NOT_OK_LIGHT),
    ]
    if None in verdicts:
        tiles.append(
            (verdicts.count(None), texts["check"], theme.WARN, theme.WARN_LIGHT)
        )

    gap = 0.012
    width = (0.40 - gap * (len(tiles) - 1)) / len(tiles)
    for index, (number, label, colour, background) in enumerate(tiles):
        _tile(
            fig, 0.56 + index * (width + gap), 0.70, width, 0.115,
            number, label, colour, background,
        )

    # Method
    fig.text(
        0.56, 0.655, texts["method_title"],
        fontsize=9.5, fontweight="bold", color=theme.TEXT,
    )
    fig.text(
        0.56, 0.643, texts["method"],
        fontsize=7.5, color=theme.MUTED, va="top", wrap=True,
        linespacing=1.4,
    )

    return min(y, 0.52)


def _table_rows(samples, language, texts) -> list[list[str]]:
    rows = []
    for sample in samples:
        values = [
            _number(sample.L1, 3, texts),
            _number(sample.L2, 3, texts),
            _number(sample.F2, 1, texts),
            _number(sample.Fmax, 1, texts),
            _number(sample.Fmin, 1, texts),
            _number(sample.force_span, 1, texts),
            _verdict(sample.l1_ok, texts),
            _verdict(sample.f2_ok, texts),
            _result(sample, texts),
        ]
        if language == "de":
            rows.append([_sample_name(sample, "de"), str(sample.number), *values])
        else:
            rows.append([_sample_name(sample, "en"), *values])
    return rows


def _column_widths(count: int) -> list[float]:
    """First column (sample name) wider than the value columns."""
    first = 0.17
    return [first] + [(1 - first) / (count - 1)] * (count - 1)


def _draw_table(fig, top, bottom, title, texts, rows, chunk) -> float:
    """Draw the result table between top and bottom (figure coords)."""

    fig.text(0.04, top, title, fontsize=11, fontweight="bold", color=theme.TEXT)

    row_height = 0.033
    height = row_height * (len(rows) + 1)
    ax = fig.add_axes((0.04, top - 0.015 - height, 0.92, height))
    ax.axis("off")

    table = ax.table(
        cellText=rows,
        colLabels=texts["columns"],
        cellLoc="center",
        colWidths=_column_widths(len(texts["columns"])),
        loc="upper center",
        bbox=(0, 0, 1, 1),
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.5)

    verdict_columns = range(len(texts["columns"]) - 3, len(texts["columns"]))

    for (row, column), cell in table.get_celld().items():
        cell.set_edgecolor(theme.BORDER)
        cell.set_linewidth(0.6)

        if row == 0:
            cell.set_facecolor(theme.ACCENT)
            cell.get_text().set_color("white")
            cell.get_text().set_fontweight("bold")
            continue

        cell.set_facecolor("white" if row % 2 else "#F8FAFC")

        if column == 0 and chunk[row - 1].flagged:
            cell.set_facecolor(theme.WARN_LIGHT)
            cell.get_text().set_color(theme.WARN)
            cell.get_text().set_fontweight("bold")

        if column in verdict_columns:
            text = cell.get_text().get_text()
            if text == texts["pass"]:
                cell.set_facecolor(theme.OK_LIGHT)
                cell.get_text().set_color(theme.OK)
                cell.get_text().set_fontweight("bold")
            elif text == texts["fail"]:
                cell.set_facecolor(theme.NOT_OK_LIGHT)
                cell.get_text().set_color(theme.NOT_OK)
                cell.get_text().set_fontweight("bold")
            elif text == texts["check"]:
                cell.set_facecolor(theme.WARN_LIGHT)
                cell.get_text().set_color(theme.WARN)
                cell.get_text().set_fontweight("bold")

    return top - 0.015 - height


def _draw_remarks(fig, top, texts, language, chunk) -> None:
    """List errors and warnings below the table."""

    remarks = [
        (sample, " ".join(_notes(sample, language, texts)))
        for sample in chunk
        if _notes(sample, language, texts)
    ]
    if not remarks:
        return

    fig.text(
        0.04, top - 0.035, texts["remarks"],
        fontsize=9.5, fontweight="bold", color=theme.TEXT,
    )
    y = top - 0.06
    size, width, line = (8, 190, 0.020) if len(remarks) <= 4 else (7, 220, 0.017)
    for sample, remark in remarks:
        lines = textwrap.wrap(
            f"{_sample_name(sample, language)}: {remark}", width
        )
        if y - line * (len(lines) - 1) < 0.06:
            fig.text(0.04, y, "…", fontsize=size, color=theme.MUTED)
            break
        colour = theme.NOT_OK if sample.error_kind else theme.WARN
        for text in lines:
            fig.text(0.04, y, text, fontsize=size, color=colour)
            y -= line
        y -= line * 0.3


def _plot_page(fig, sample, params, language, texts) -> None:
    ax = fig.add_axes((0.08, 0.25, 0.86, 0.59))
    title = texts["plot_title"].format(
        name=sample.sheet_name, number=sample.number
    )
    draw_cycle(
        ax,
        title,
        sample.mean_curve,
        params.mode,
        sample.l1_point,
        sample.l2_point,
        language,
        target_force=params.target_force,
    )

    colour = {True: theme.OK, False: theme.NOT_OK, None: theme.WARN}[
        sample.verdict
    ]

    if sample.error_kind is None:
        summary = texts["plot_summary"].format(
            L1=_number(sample.L1, 3, texts),
            F2=(
                f"{_number(sample.F2, 1, texts)} N"
                if sample.F2 is not None
                else texts["f2_none"]
            ),
            l1=_verdict(sample.l1_ok, texts),
            f2=_verdict(sample.f2_ok, texts),
            result=_result(sample, texts),
        )
        fig.text(
            0.5, 0.165, summary,
            ha="center", fontsize=11, fontweight="bold", color=colour,
        )

    notes = _notes(sample, language, texts)
    if notes:
        fig.text(
            0.5, 0.135 if sample.error_kind is None else 0.165,
            "\n".join(textwrap.fill(note, 150) for note in notes),
            ha="center", va="top", fontsize=8.5, color=colour,
            linespacing=1.4,
        )


# ============================================================
# Public function
# ============================================================

def create_report(
    output_file: Path,
    language: str,
    params: TestParameters,
    samples: list[SampleResult],
    source: Path | None = None,
    created: datetime | None = None,
) -> Path:
    """Write a PDF report: overview + result table, then one plot per sample."""

    texts = TEXTS[language]
    created = created or datetime.now()

    chunks = [samples[:ROWS_FIRST_PAGE]]
    rest = samples[ROWS_FIRST_PAGE:]
    while rest:
        chunks.append(rest[:ROWS_PER_PAGE])
        rest = rest[ROWS_PER_PAGE:]

    plotted = [sample for sample in samples if sample.mean_curve is not None]
    pages = len(chunks) + len(plotted)
    page = 0

    with PdfPages(output_file) as pdf:

        for index, chunk in enumerate(chunks):
            page += 1
            fig = plt.figure(figsize=A4_LANDSCAPE)

            if index == 0:
                _header(fig, texts, params.mode)
                top = _overview(fig, texts, params, samples, source, created)
                title = texts["table_title"]
            else:
                _header(fig, texts, params.mode, small=True)
                top = 0.86
                title = texts["table_continued"]

            rows = _table_rows(chunk, language, texts)
            bottom = _draw_table(fig, top, 0.1, title, texts, rows, chunk)
            _draw_remarks(fig, bottom, texts, language, chunk)
            _footer(fig, texts, page, pages)

            pdf.savefig(fig)
            plt.close(fig)

        for sample in plotted:
            page += 1
            fig = plt.figure(figsize=A4_LANDSCAPE)
            _header(fig, texts, params.mode, small=True)
            _plot_page(fig, sample, params, language, texts)
            _footer(fig, texts, page, pages)
            pdf.savefig(fig)
            plt.close(fig)

        info = pdf.infodict()
        info["Title"] = f"{texts['title']} {params.mode}"
        info["CreationDate"] = created

    return output_file


def report_path(export_folder: Path, language: str, mode: str) -> Path:
    return export_folder / f"{TEXTS[language]['file']}_{mode}.pdf"
