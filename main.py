"""
Evaluation of force-distance measurements (modes 18651 and 18653).

Start this file (or start.bat on Windows) and follow the dialogs.
"""

import sys
import traceback
from datetime import datetime
from pathlib import Path

APP_FOLDER = Path(__file__).resolve().parent
ERROR_LOG = APP_FOLDER / "fehler.log"


def _fatal(message: str) -> None:
    """Show an error even when no console is visible (pythonw)."""

    try:
        from src.user_input import show_error

        show_error(message)
    except Exception:  # noqa: BLE001 - last resort
        import tkinter
        from tkinter import messagebox

        root = tkinter.Tk()
        root.withdraw()
        messagebox.showerror("Fehler", message, parent=root)
        root.destroy()


def _write_error_log() -> Path:
    ERROR_LOG.write_text(
        f"{datetime.now():%d.%m.%Y %H:%M:%S}\n\n{traceback.format_exc()}",
        encoding="utf-8",
    )
    return ERROR_LOG


try:
    import pandas as pd

    from src.config import DEFAULTS, TestParameters
    from src.cycle_detector import (
        calculate_force_range,
        calculate_l1_l2,
        calculate_mean_force_curve,
        get_last_cycle,
        is_within_tolerance,
        measured_range,
    )
    from src.excel_reader import load_workbook
    from src.exporter import LANGUAGES, plot_folder, save_plots
    from src.report import SampleResult, create_report, report_path
    from src.user_input import (
        ask_acceptance_limits,
        ask_test_values,
        enable_high_dpi,
        format_decimal,
        run_with_progress,
        select_excel_file,
        select_export_folder,
        select_mode,
        show_summary,
    )
except Exception:  # noqa: BLE001 - e.g. broken installation
    if __name__ == "__main__":
        _fatal(
            "Das Programm konnte nicht gestartet werden "
            "(Programmpakete fehlen oder sind beschädigt).\n\n"
            "Lösung: Im Programmordner den Ordner „.venv“ löschen und "
            "start.bat erneut starten.\n\n"
            f"Details: {_write_error_log()}"
        )
        sys.exit(1)
    raise


OK = "i. O."
NOT_OK = "n. i. O."
UNCLEAR = "prüfen"


def _verdict(passed: bool | None) -> str | None:
    if passed is None:
        return None
    return OK if passed else NOT_OK


def _result(sample: SampleResult) -> str:
    verdict = sample.verdict
    return UNCLEAR if verdict is None else _verdict(verdict)


def _de(value: float, decimals: int = 3) -> str:
    return format_decimal(round(value, decimals))


# ============================================================
# Evaluation of one worksheet
# ============================================================

def _range_warnings(sample: SampleResult, params: TestParameters) -> None:
    """
    L2 lies outside the measured range: explain why and what it means
    (German for the internal outputs, English for the customer report).
    """

    L1, L2 = sample.L1, sample.L2
    low = sample.range_min
    l1_lower_limit = params.l1_nominal - params.l1_tolerance

    de = (
        f"L2 = {_de(L2)} mm liegt unter dem tiefsten Messpunkt des letzten "
        f"Zyklus ({_de(low)} mm), F2 ist nicht bestimmbar."
    )
    en = (
        f"L2 = {L2:.3f} mm lies below the lowest measured point of the "
        f"last cycle ({low:.3f} mm), F2 cannot be determined."
    )

    if L1 < l1_lower_limit:
        de += (
            f" Ursache: L1 = {_de(L1)} mm ist zu niedrig "
            f"(Soll {_de(params.l1_nominal)} ± {_de(params.l1_tolerance)} mm)."
        )
        en += (
            f" Cause: L1 = {L1:.3f} mm is too low "
            f"(limit {params.l1_nominal:g} ± {params.l1_tolerance:g} mm)."
        )
    else:
        de += (
            " Ursache: Prüfweg zu kurz, die Messung müsste mindestens bis "
            f"{_de(L2)} mm gehen."
        )
        en += (
            " Cause: test stroke too short, the measurement would have to "
            f"reach at least {L2:.3f} mm."
        )

    if L2 < 0:
        de += " L2 ist negativ."
        en += " L2 is negative."

    de += f" Fmax/Fmin nur zwischen {_de(low)} mm und L1 ermittelt."
    en += f" Fmax/Fmin only determined between {low:.3f} mm and L1."

    sample.warnings_de.append(de)
    sample.warnings_en.append(en)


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

    sample.range_min, sample.range_max = measured_range(sample.mean_curve)

    print(f"Messpunkte letzter Zyklus: {len(last_cycle)}")
    print(
        f"Messbereich: {_de(sample.range_min)} bis "
        f"{_de(sample.range_max)} mm"
    )

    # L1/F1, L2/F2, Fmax/Fmin and acceptance check
    try:
        L1, F1, L2, F2 = calculate_l1_l2(
            sample.mean_curve,
            target_force=params.target_force,
            height_difference=params.height_difference,
        )
    except ValueError as error:
        print(f"\nBerechnung L1/L2 nicht möglich: {error}")
        sample.error_kind = "l1l2"
        sample.error = str(error)
    else:
        sample.L1, sample.F1, sample.L2, sample.F2 = L1, F1, L2, F2

        sample.l1_ok = is_within_tolerance(
            L1, params.l1_nominal, params.l1_tolerance
        )
        if F2 is not None:
            sample.f2_ok = is_within_tolerance(
                F2, params.f2_nominal, params.f2_tolerance
            )
        else:
            _range_warnings(sample, params)

        try:
            sample.Fmax, sample.Fmin, sample.force_span = (
                calculate_force_range(last_cycle, L1, L2)
            )
        except ValueError as error:
            print(f"Fmax/Fmin nicht bestimmbar: {error}")

        print(f"L1 = {_de(L1)} mm -> {_verdict(sample.l1_ok)}")
        if F2 is None:
            print("F2 nicht bestimmbar")
        else:
            print(f"F2 = {_de(F2, 1)} N -> {_verdict(sample.f2_ok)}")

        for warning in sample.warnings_de:
            print(f"HINWEIS: {warning}")

    # Save plots (German + English) regardless of whether L1/L2 was found
    save_plots(
        sheet_name,
        sample_number,
        sample.mean_curve,
        export_folder,
        params.mode,
        l1_point=sample.l1_point,
        l2_point=sample.l2_point,
        target_force=params.target_force,
    )

    return sample


# ============================================================
# Result table, files
# ============================================================

def result_row(sample: SampleResult) -> dict:
    """One row of the CSV result table."""

    remarks = ([sample.error] if sample.error else []) + sample.warnings_de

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
        "Messbereich von [mm]": sample.range_min,
        "Messbereich bis [mm]": sample.range_max,
        "Prüfung L1": _verdict(sample.l1_ok),
        "Prüfung F2": _verdict(sample.f2_ok),
        "Ergebnis": _result(sample),
        "Werte unsicher": "ja" if sample.flagged else None,
        "Bemerkung": " ".join(remarks) or None,
    }


DECIMALS = {
    "L1 [mm]": 6,
    "F1 [N]": 3,
    "L2 [mm]": 6,
    "F2 [N]": 3,
    "Fmax [N]": 3,
    "Fmin [N]": 3,
    "Fmax-Fmin [N]": 3,
    "Messbereich von [mm]": 3,
    "Messbereich bis [mm]": 3,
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

    print(
        results_df.drop(columns=["Bemerkung"]).to_string(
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

    for _, row in results_df[results_df["Bemerkung"].notna()].iterrows():
        print(f"\n{row['Blatt']}: {row['Bemerkung']}")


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


def _no_progress(done: int, total: int, text: str) -> None:
    pass


def run_evaluation(
    excel_file: Path,
    export_folder: Path,
    params: TestParameters,
    progress=_no_progress,
) -> tuple[list[SampleResult], list[Path], list[str]] | None:
    """
    Evaluate all worksheets of the Excel file and export CSV,
    plots and PDF reports.

    progress(done, total, text) is called to update a loading screen.

    Returns (samples, created files/folders, problems) or None
    if the file contains no measurement data.
    """

    progress(0, 0, "Messdatei wird gelesen …")

    workbook = load_workbook(excel_file)

    print("\nDatei geladen:")
    print(excel_file)

    if not workbook:
        print("\nKeine gültigen Messdaten gefunden.")
        return None

    total = len(workbook) + 1  # + reports
    samples = []

    for number, (sheet_name, data) in enumerate(workbook.items(), start=1):
        progress(
            number - 1,
            total,
            f"Probe {number} von {len(workbook)} wird ausgewertet: {sheet_name}",
        )
        samples.append(
            evaluate_sheet(sheet_name, number, data, params, export_folder)
        )

    progress(total - 1, total, "Berichte werden erstellt …")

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

    progress(total, total, "Fertig")

    return samples, created, problems


# ============================================================
# Run log (replaces the console window)
# ============================================================

class _RunLog:
    """Collects all printed text; still prints if a console exists."""

    def __init__(self, original) -> None:
        self.original = original
        self.parts: list[str] = []

    def write(self, text: str) -> int:
        self.parts.append(text)
        if self.original is not None:
            try:
                self.original.write(text)
            except Exception:  # noqa: BLE001 - console gone
                pass
        return len(text)

    def flush(self) -> None:
        if self.original is not None:
            try:
                self.original.flush()
            except Exception:  # noqa: BLE001
                pass

    def text(self) -> str:
        return "".join(self.parts)


def _run() -> None:

    log = _RunLog(sys.stdout)
    sys.stdout = log

    enable_high_dpi()

    print("=== Auswertung 18651 / 18653 ===")
    print(f"{datetime.now():%d.%m.%Y %H:%M}")

    mode = select_mode()
    params = DEFAULTS[mode]

    params = ask_test_values(params)
    params = ask_acceptance_limits(params)

    print_parameters(params)

    excel_file = select_excel_file()
    export_folder = select_export_folder()

    print(f"\nExportordner: {export_folder}")

    outcome = run_with_progress(
        lambda progress: run_evaluation(
            excel_file, export_folder, params, progress
        )
    )

    created: list[Path] = []
    problems: list[str] = []
    samples: list[SampleResult] = []

    if outcome is None:
        problems.append("Die Datei enthält keine gültigen Messdaten.")
    else:
        samples, created, problems = outcome

    log_file = export_folder / f"Protokoll_{params.mode}.txt"
    try:
        log_file.write_text(log.text(), encoding="utf-8")
        created.append(log_file)
    except OSError:
        pass

    verdicts = [sample.verdict for sample in samples]
    flagged = sum(sample.flagged for sample in samples)
    notes = []
    if flagged:
        notes.append(
            f"{flagged} Probe(n) mit unsicheren Werten (L2 außerhalb des "
            "Messbereichs). Details in Bericht und CSV (Spalte „Bemerkung“)."
        )

    show_summary(
        export_folder,
        total=len(samples),
        passed=verdicts.count(True),
        failed=verdicts.count(False),
        unclear=verdicts.count(None),
        created=created,
        problems=problems,
        notes=notes,
    )


def main() -> None:
    """Run the measurement evaluation with dialogs."""

    try:
        _run()
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001 - show every error to the user
        log_path = _write_error_log()
        _fatal(
            "Bei der Auswertung ist ein unerwarteter Fehler aufgetreten.\n\n"
            f"Die Details stehen in:\n{log_path}\n\n"
            "Bitte diese Datei zusammen mit der Messdatei an die "
            "zuständige Person weitergeben."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
