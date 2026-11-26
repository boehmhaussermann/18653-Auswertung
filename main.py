"""
Evaluation of force-distance measurements (modes 18651 and 18653).

Start this file (or start.bat on Windows) and follow the dialogs.
"""

from pathlib import Path

import pandas as pd

from src.config import DEFAULTS, TestParameters
from src.cycle_detector import (
    calculate_force_range,
    calculate_l1_l2,
    calculate_mean_force_curve,
    get_last_cycle,
    is_within_tolerance,
)
from src.excel_reader import load_workbook
from src.exporter import save_plots
from src.user_input import (
    ask_acceptance_limits,
    ask_test_values,
    format_decimal,
    select_excel_file,
    select_export_folder,
    select_mode,
)


OK = "i. O."
NOT_OK = "n. i. O."


def _verdict(passed: bool) -> str:
    return OK if passed else NOT_OK


def evaluate_sheet(
    sheet_name: str,
    sample_number: int,
    data: pd.DataFrame,
    params: TestParameters,
    export_folder: Path,
) -> dict:
    """Evaluate one worksheet and return one row of the result table."""

    row: dict = {"Blatt": sheet_name, "Sample (EN)": sample_number}

    print(f"\n--- {sheet_name} (Sample {sample_number}) ---")
    print(f"Messpunkte: {len(data)}")

    # Last cycle and mean curve of loading/unloading
    try:
        last_cycle = get_last_cycle(data, threshold=params.cycle_threshold)
        mean_curve = calculate_mean_force_curve(last_cycle)
    except ValueError as error:
        print(f"Auswertung nicht möglich: {error}")
        row["Ergebnis"] = NOT_OK
        row["Bemerkung"] = str(error)
        return row

    print(f"Messpunkte letzter Zyklus: {len(last_cycle)}")

    # L1/F1, L2/F2, Fmax/Fmin and acceptance check
    l1_point = None
    l2_point = None

    try:
        L1, F1, L2, F2 = calculate_l1_l2(
            mean_curve,
            target_force=params.target_force,
            height_difference=params.height_difference,
        )

        Fmax, Fmin, force_span = calculate_force_range(last_cycle, L1, L2)

        l1_ok = is_within_tolerance(L1, params.l1_nominal, params.l1_tolerance)
        f2_ok = is_within_tolerance(F2, params.f2_nominal, params.f2_tolerance)

        row.update(
            {
                "L1 [mm]": L1,
                "F1 [N]": F1,
                "L2 [mm]": L2,
                "F2 [N]": F2,
                "Fmax [N]": Fmax,
                "Fmin [N]": Fmin,
                "Fmax-Fmin [N]": force_span,
                "Prüfung L1": _verdict(l1_ok),
                "Prüfung F2": _verdict(f2_ok),
                "Ergebnis": _verdict(l1_ok and f2_ok),
            }
        )

        l1_point = (L1, F1)
        l2_point = (L2, F2)

        print(f"L1 = {format_decimal(round(L1, 3))} mm -> {_verdict(l1_ok)}")
        print(f"F2 = {format_decimal(round(F2, 1))} N -> {_verdict(f2_ok)}")

    except ValueError as error:
        print(f"\nBerechnung L1/L2 nicht möglich: {error}")
        row["Ergebnis"] = NOT_OK
        row["Bemerkung"] = str(error)

    # Save plots (German + English) regardless of whether L1/L2 was found
    save_plots(
        sheet_name,
        sample_number,
        mean_curve,
        export_folder,
        params.mode,
        l1_point=l1_point,
        l2_point=l2_point,
    )

    return row


COLUMNS = [
    "Blatt",
    "Sample (EN)",
    "L1 [mm]",
    "F1 [N]",
    "L2 [mm]",
    "F2 [N]",
    "Fmax [N]",
    "Fmin [N]",
    "Fmax-Fmin [N]",
    "Prüfung L1",
    "Prüfung F2",
    "Ergebnis",
    "Bemerkung",
]

DECIMALS = {
    "L1 [mm]": 6,
    "F1 [N]": 3,
    "L2 [mm]": 6,
    "F2 [N]": 3,
    "Fmax [N]": 3,
    "Fmin [N]": 3,
    "Fmax-Fmin [N]": 3,
}


def print_parameters(params: TestParameters) -> None:
    print(f"\nPrüfmodus: {params.mode}")
    print(f"Prüfkraft F1:        {format_decimal(params.target_force)} N")
    print(f"Wegdifferenz L1-L2:  {format_decimal(params.height_difference)} mm")
    print(
        f"Prüfgrenze L1:       {format_decimal(params.l1_nominal)} "
        f"± {format_decimal(params.l1_tolerance)} mm"
    )
    print(
        f"Prüfgrenze F2:       {format_decimal(params.f2_nominal)} "
        f"± {format_decimal(params.f2_tolerance)} N"
    )


def run_evaluation(
    excel_file: Path,
    export_folder: Path,
    params: TestParameters,
) -> pd.DataFrame | None:
    """Evaluate all worksheets of the Excel file and export results."""

    workbook = load_workbook(excel_file)

    print("\nDatei geladen:")
    print(excel_file)

    if not workbook:
        print("\nKeine gültigen Messdaten gefunden.")
        return None

    results = [
        evaluate_sheet(sheet_name, number, data, params, export_folder)
        for number, (sheet_name, data) in enumerate(workbook.items(), start=1)
    ]

    results_df = pd.DataFrame(results).reindex(columns=COLUMNS)

    # Rounded copy for console and CSV
    output_df = results_df.copy()
    for column, decimals in DECIMALS.items():
        output_df[column] = output_df[column].round(decimals)

    print("\n\n==============================================")
    print(f"ERGEBNISÜBERSICHT – Modus {params.mode}")
    print("==============================================")
    print_parameters(params)
    print()

    console_df = output_df.drop(columns=["Bemerkung"])
    if results_df["Bemerkung"].notna().any():
        console_df["Bemerkung"] = output_df["Bemerkung"]

    print(
        console_df.to_string(
            index=False,
            na_rep="-",
            formatters={
                column: (
                    lambda x, d=decimals: "-"
                    if pd.isna(x)
                    else f"{x:.{d}f}".replace(".", ",")
                )
                for column, decimals in DECIMALS.items()
            },
        )
    )

    results_csv = export_folder / f"Ergebnisübersicht_{params.mode}.csv"

    # utf-8-sig: Excel then shows umlauts (ü, ä, ...) correctly
    output_df.to_csv(
        results_csv,
        index=False,
        sep=";",
        decimal=",",
        encoding="utf-8-sig",
    )

    print(f"\nCSV gespeichert: {results_csv}")

    return results_df


def main() -> None:
    """Run the measurement evaluation with dialogs."""

    print("=== Auswertung 18651 / 18653 ===\n")

    mode = select_mode()
    params = DEFAULTS[mode]

    params = ask_test_values(params)
    params = ask_acceptance_limits(params)

    print_parameters(params)

    excel_file = select_excel_file()
    export_folder = select_export_folder()

    print(f"\nExportordner: {export_folder}")

    run_evaluation(excel_file, export_folder, params)


if __name__ == "__main__":
    main()
