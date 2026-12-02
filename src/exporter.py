from pathlib import Path

import matplotlib

# Render to files only; avoids conflicts with the tkinter dialogs.
matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src import theme  # noqa: E402


# Texts and number format per plot language.
#   "de": internal plots (German, decimal comma)
#   "en": plots for customers (English, decimal point)
LANGUAGES: dict[str, dict[str, str]] = {
    "de": {
        "folder": "Diagramme_DE",
        "file_suffix": "Auswertung",
        "loading": "Belastung",
        "unloading": "Entlastung",
        "mean": "Mittelwertkurve",
        "x_label": "Weg [mm]",
        "y_label": "Kraft [N]",
        "mode": "Modus",
        "decimal": ",",
        "saved": "Diagramm (DE) gespeichert",
        "target": "Prüfkraft F1 = {force} N",
        "outside": "außerhalb des Messbereichs,\nF2 nicht bestimmbar",
    },
    "en": {
        "folder": "Diagrams_EN",
        "file_suffix": "Evaluation",
        "loading": "Loading",
        "unloading": "Unloading",
        "mean": "Mean curve",
        "x_label": "Distance [mm]",
        "y_label": "Force [N]",
        "mode": "",  # English title is exactly "Sample <n>"
        "decimal": ".",
        "saved": "Diagramm (EN) gespeichert",
        "target": "Test force F1 = {force} N",
        "outside": "outside the measured range,\nF2 not determinable",
    },
}


def plot_folder(export_folder: Path, language: str) -> Path:
    """Return (and create) the sub folder for plots of one language."""

    folder = export_folder / LANGUAGES[language]["folder"]
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def draw_cycle(
    ax,
    title: str,
    mean_curve: pd.DataFrame,
    mode: str,
    l1_point: tuple[float, float] | None = None,
    l2_point: tuple[float, float] | None = None,
    language: str = "de",
    target_force: float | None = None,
) -> None:
    """
    Draw loading, unloading and mean force curve of the last cycle
    into the given axes. If given, L1/F1 and L2/F2 are marked and the
    searched force F1 is shown as a horizontal dotted line.
    Used for the PNG files and the PDF reports.
    """

    texts = LANGUAGES[language]

    if target_force is not None:
        ax.axhline(
            target_force,
            color=theme.MUTED,
            linestyle=":",
            linewidth=1.3,
            zorder=1,
            label=texts["target"].format(
                force=f"{target_force:g}".replace(".", texts["decimal"])
            ),
        )

    ax.plot(
        mean_curve["distance"],
        mean_curve["first_half_force"],
        color=theme.LOADING,
        linewidth=1.25,
        label=texts["loading"],
    )

    ax.plot(
        mean_curve["distance"],
        mean_curve["second_half_force"],
        color=theme.UNLOADING,
        linewidth=1.00,
        label=texts["unloading"],
    )

    ax.plot(
        mean_curve["distance"],
        mean_curve["mean_force"],
        color=theme.MEAN,
        linewidth=1.50,
        label=texts["mean"],
    )

    for point, name in ((l1_point, "L1"), (l2_point, "L2")):

        if point is None:
            continue

        distance, force = point
        force_name = "F1" if name == "L1" else "F2"

        if force is None:
            # L2 outside the measured range: F2 cannot be read off.
            ax.axvline(
                distance, color=theme.WARN, linestyle="--", linewidth=1.2,
            )
            ax.annotate(
                f"{name} = {distance:.3f} mm\n{texts['outside']}".replace(
                    ".", texts["decimal"], 1
                ),
                xy=(distance, 0.5),
                xycoords=("data", "axes fraction"),
                xytext=(6, 0),
                textcoords="offset points",
                fontsize=9,
                color=theme.WARN,
                va="center",
            )
            continue

        ax.plot(distance, force, "o", color="black", markersize=6)

        label = f"{name} = {distance:.3f} mm\n{force_name} = {force:.1f} N"

        ax.annotate(
            label.replace(".", texts["decimal"]),
            xy=(distance, force),
            xytext=(10, 10),
            textcoords="offset points",
            fontsize=9,
        )

    if texts["mode"]:
        title = f"{title} ({texts['mode']} {mode})"

    ax.set_title(title, fontsize=14, fontweight="bold", color=theme.TEXT)
    ax.set_xlabel(texts["x_label"], fontsize=11)
    ax.set_ylabel(texts["y_label"], fontsize=11)

    ax.grid(True, color=theme.GRID, linewidth=0.7, alpha=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False)


def plot_last_cycle(
    title: str,
    mean_curve: pd.DataFrame,
    output_folder: Path,
    mode: str,
    l1_point: tuple[float, float] | None = None,
    l2_point: tuple[float, float] | None = None,
    language: str = "de",
    target_force: float | None = None,
) -> Path:
    """Save the cycle plot as a PNG in output_folder."""

    texts = LANGUAGES[language]

    fig, ax = plt.subplots(figsize=(12, 6))
    draw_cycle(
        ax, title, mean_curve, mode, l1_point, l2_point, language,
        target_force=target_force,
    )
    fig.tight_layout()

    file_stem = title.replace(" ", "_")

    output_file = (
        output_folder / f"{file_stem}_{texts['file_suffix']}_{mode}.png"
    )

    fig.savefig(output_file, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"{texts['saved']}: {output_file}")

    return output_file


def save_plots(
    sheet_name: str,
    sample_number: int,
    mean_curve: pd.DataFrame,
    export_folder: Path,
    mode: str,
    l1_point: tuple[float, float] | None = None,
    l2_point: tuple[float, float] | None = None,
    target_force: float | None = None,
) -> None:
    """
    Save the plot in German (internal) and English (customers).

    German plots are titled with the worksheet name, English plots
    with "Sample <n>" so no internal sheet names reach customers.
    """

    titles = {
        "de": sheet_name,
        "en": f"Sample {sample_number}",
    }

    for language in LANGUAGES:
        plot_last_cycle(
            titles[language],
            mean_curve,
            plot_folder(export_folder, language),
            mode,
            l1_point=l1_point,
            l2_point=l2_point,
            language=language,
            target_force=target_force,
        )
