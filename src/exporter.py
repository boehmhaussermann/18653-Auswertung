from pathlib import Path

import matplotlib

# Render to files only; avoids conflicts with the tkinter dialogs.
matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402


def plot_last_cycle(
    sheet_name: str,
    mean_curve: pd.DataFrame,
    output_folder: Path,
    mode: str,
    l1_point: tuple[float, float] | None = None,
    l2_point: tuple[float, float] | None = None,
) -> Path:
    """
    Save loading, unloading and mean force curve of the last cycle
    as a PNG. If given, L1/F1 and L2/F2 are marked in the plot.
    """

    plt.figure(figsize=(12, 6))

    plt.plot(
        mean_curve["distance"],
        mean_curve["first_half_force"],
        color="#2F5597",
        linewidth=1.25,
        label="Belastung",
    )

    plt.plot(
        mean_curve["distance"],
        mean_curve["second_half_force"],
        color="#548235",
        linewidth=1.00,
        label="Entlastung",
    )

    plt.plot(
        mean_curve["distance"],
        mean_curve["mean_force"],
        color="#C00000",
        linewidth=1.50,
        label="Mittelwertkurve",
    )

    for point, name in ((l1_point, "L1"), (l2_point, "L2")):

        if point is None:
            continue

        distance, force = point
        force_name = "F1" if name == "L1" else "F2"

        plt.plot(distance, force, "o", color="black", markersize=6)

        plt.annotate(
            f"{name} = {distance:.3f} mm\n{force_name} = {force:.1f} N".replace(
                ".", ","
            ),
            xy=(distance, force),
            xytext=(10, 10),
            textcoords="offset points",
            fontsize=9,
        )

    plt.title(
        f"{sheet_name} (Modus {mode})",
        fontsize=14,
        fontweight="bold",
    )

    plt.xlabel("Weg [mm]", fontsize=11)
    plt.ylabel("Kraft [N]", fontsize=11)

    plt.grid(True, color="#D9DEE3", linewidth=0.7, alpha=0.8)
    plt.legend(frameon=False)
    plt.tight_layout()

    output_file = output_folder / f"{sheet_name}_Auswertung_{mode}.png"

    plt.savefig(output_file, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"Diagramm gespeichert: {output_file}")

    return output_file
