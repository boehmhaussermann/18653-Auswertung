"""
Evaluation of force-distance measurements (modes 18651 and 18653).

Start this file (or start.bat on Windows) and follow the dialogs.
"""

from datetime import datetime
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
from src.exporter import LANGUAGES, plot_folder, save_plots
from src.report import SampleResult, create_report, report_path
from src.user_input import (
    ask_acceptance_limits,
    ask_test_values,
    enable_high_dpi,
    format_decimal,
    select_excel_file,
    select_export_folder,
    select_mode,
    show_summary,
)


OK = "i. O."
NOT_OK = "n. i. O."


def _verdict(passed: bool | None) -> str | None:
    if passed is None:
        return None
    return OK if passed else NOT_OK


def evaluate_sheet(
    sheet_name: str,
    sample_number: int,
    data: pd.DataFrame,
    params: TestParameters,
    export_folder: Path,
) -> SampleResult:
    """Evaluate one worksheet."""

    sample = SampleResult(sheet_name=sheet_name, number=sample_number)

    print(f"\n--- {sheet_name} (Sample {sample_number}) ---")
    print(f"Messpunkte: {len(data)}")

    # Last cycle and mean curve of loading/unloading
    try:
        last_cycle = get_last_cycle(data, threshold=params.cycle_threshold)
        sample.mean_curve = calculate_mean_force_curve(last_cycle)
    except ValueError as error:
        print(f"Auswertung nicht möglich: {error}")
        sample.error_kind = "cycle"
        sample.error = str(error)
        return sample

    print(f"Messpunkte letzter Zyklus: {len(last_cycle)}")

    # L1/F1, L2/F2, Fmax/Fmin and acceptance check
    try:
        L1, F1, L2, F2 = calculate_l1_l2(
            sample.mean_curve,
            target_force=params.target_force,
            height_difference=params.height_difference,
        )

        Fmax, Fmin, force_span = calculate_force_range(last_cycle, L1, L2)

        sample.L1, sample.F1, sample.L2, sample.F2 = L1, F1, L2, F2
        sample.Fmax, sample.Fmin, sample.force_span = Fmax, Fmin, force_span
        sample.l1_ok = is_within_tolerance(
            L1, params.l1_nominal, params.l1_tolerance
        )
        sample.f2_ok = is_within_tolerance(
            F2, params.f2_nominal, params.f2_tolerance
        )

        print(f"L1 = {format_decimal(round(L1, 3))} mm -> {_verdict(sample.l1_ok)}")
        print(f"F2 = {format_decimal(round(F2, 1))} N -> {_verdict(sample.f2_ok)}")

    except ValueError as error:
        print(f"\nBerechnung L1/L2 nicht möglich: {error}")
        sample.error_kind = "l1l2"
        sample.error = str(error)

    # Save plots (German + English) regardless of whether L1/L2 was found
    save_plots(
        sheet_name,
        sample_number,
        sample.mean_curve,
        export_folder,
        params.mode,
        l1_point=sample.l1_point,
        l2_point=sample.l2_point,
    )

    return sample


def result_row(sample: SampleResult) -> dict:
    """One row of the CSV result table."""

    return {
        "Blatt": sample.sheet_name,
        "Sample (EN)": sample.number,
        "L1 [mm]": sample.L1,
        "F1 [N]": sample.F1,
        "L2 [mm]": sample.L2,
        "F2 [N]": sample.F2,
        "Fmax [N]": sample.Fmax,
        "Fmin [N]": sample.Fmin,
        "Fmax-Fmin [N]": sample.force_span,
        "Prüfung L1": _verdict(sample.l1_ok),
        "Prüfung F2": _verdict(sample.f2_ok),
        "Ergebnis": _verdict(sample.passed),
        "Bemerkung": sample.error,
    }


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


def _print_table(results_df: pd.DataFrame, params: TestParameters) -> None:

    print("\n\n==============================================")
    print(f"ERGEBNISÜBERSICHT – Modus {params.mode}")
    print("==============================================")
    print_parameters(params)
    print()

    console_df = results_df.drop(columns=["Bemerkung"])
    if results_df["Bemerkung"].notna().any():
        console_df["Bemerkung"] = results_df["Bemerkung"]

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


def _save(description: str, path: Path, write, problems: list[str]) -> bool:
    """Write a file; a file that is open in another program is reported."""

    try:
        write()
    except PermissionError:
        message = (
            f"{path.name} konnte nicht gespeichert werden. "
            "Ist die Datei noch geöffnet? Bitte schließen und erneut auswerten."
        )
        print(f"\nFEHLER: {message}")
        problems.append(message)
        return False

    print(f"{description} gespeichert: {path}")
    return True


def run_evaluation(
    excel_file: Path,
    export_folder: Path,
    params: TestParameters,
) -> tuple[list[SampleResult], list[Path], list[str]] | None:
    """
    Evaluate all worksheets of the Excel file and export CSV,
    plots and PDF reports.

    Returns (samples, created files/folders, problems) or None
    if the file contains no measurement data.
    """

    workbook = load_workbook(excel_file)

    print("\nDatei geladen:")
    print(excel_file)

    if not workbook:
        print("\nKeine gültigen Messdaten gefunden.")
        return None

    samples = [
        evaluate_sheet(sheet_name, number, data, params, export_folder)
        for number, (sheet_name, data) in enumerate(workbook.items(), start=1)
    ]

    results_df = pd.DataFrame([result_row(sample) for sample in samples])
    for column, decimals in DECIMALS.items():
        results_df[column] = pd.to_numeric(results_df[column]).round(decimals)

    _print_table(results_df, params)
    print()

    created: list[Path] = []
    problems: list[str] = []

    # CSV (utf-8-sig: Excel then shows umlauts correctly)
    results_csv = export_folder / f"Ergebnisübersicht_{params.mode}.csv"
    if _save(
        "CSV",
        results_csv,
        lambda: results_df.to_csv(
            results_csv, index=False, sep=";", decimal=",",
            encoding="utf-8-sig",
        ),
        problems,
    ):
        created.append(results_csv)

    # PDF reports (German internal, English for customers)
    timestamp = datetime.now()
    for language in ("de", "en"):
        pdf = report_path(export_folder, language, params.mode)
        if _save(
            f"Bericht ({language.upper()})",
            pdf,
            lambda pdf=pdf, language=language: create_report(
                pdf, language, params, samples,
                source=excel_file, created=timestamp,
            ),
            problems,
        ):
            created.append(pdf)

    created += [plot_folder(export_folder, language) for language in LANGUAGES]

    return samples, created, problems


def main() -> None:
    """Run the measurement evaluation with dialogs."""

    enable_high_dpi()

    print("=== Auswertung 18651 / 18653 ===\n")

    mode = select_mode()
    params = DEFAULTS[mode]

    params = ask_test_values(params)
    params = ask_acceptance_limits(params)

    print_parameters(params)

    excel_file = select_excel_file()
    export_folder = select_export_folder()

    print(f"\nExportordner: {export_folder}")
    print("\nAuswertung läuft …")

    outcome = run_evaluation(excel_file, export_folder, params)

    if outcome is None:
        show_summary(
            export_folder, 0, 0, [],
            ["Die Datei enthält keine gültigen Messdaten."],
        )
        return

    samples, created, problems = outcome

    show_summary(
        export_folder,
        total=len(samples),
        passed=sum(sample.passed for sample in samples),
        created=created,
        problems=problems,
    )


if __name__ == "__main__":
    main()
