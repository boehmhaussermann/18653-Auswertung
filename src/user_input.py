"""All dialog windows shown to the user (texts are German)."""

import math
from dataclasses import replace
from pathlib import Path
from tkinter import StringVar, Tk, messagebox, ttk
from tkinter.filedialog import askdirectory, askopenfilename

from src.config import DEFAULTS, TestParameters


# ============================================================
# Number parsing / formatting
# ============================================================

def parse_decimal(text: str) -> float:
    """
    Convert user input to a float.

    Accepts both decimal separators: "5,59" and "5.59".
    Raises ValueError for anything that is not a finite number.
    """

    cleaned = text.strip().replace(" ", "").replace(",", ".")

    if not cleaned:
        raise ValueError("Leere Eingabe")

    value = float(cleaned)

    if not math.isfinite(value):
        raise ValueError("Keine endliche Zahl")

    return value


def format_decimal(value: float) -> str:
    """Format a number the German way, e.g. 5.59 -> "5,59"."""

    return f"{value:g}".replace(".", ",")


# ============================================================
# Helpers
# ============================================================

def _new_root(title: str) -> Tk:
    """Create a small, centred window that appears in front."""

    root = Tk()
    root.title(title)
    root.resizable(False, False)
    root.attributes("-topmost", True)
    root.after(300, lambda: root.attributes("-topmost", False))
    return root


def _center(root: Tk) -> None:
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() - width) // 2
    y = (root.winfo_screenheight() - height) // 3
    root.geometry(f"+{x}+{y}")


def _hidden_root() -> Tk:
    """Invisible root window for standard dialogs."""

    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    return root


# ============================================================
# Mode selection
# ============================================================

def select_mode() -> str:
    """Let the user choose between the test modes 18651 and 18653."""

    root = _new_root("Prüfmodus wählen")
    chosen: list[str] = []

    frame = ttk.Frame(root, padding=16)
    frame.grid()

    ttk.Label(
        frame,
        text="Welche Auswertung soll durchgeführt werden?",
        font=("TkDefaultFont", 11, "bold"),
    ).grid(row=0, column=0, columnspan=len(DEFAULTS), pady=(0, 12))

    def choose(mode: str) -> None:
        chosen.append(mode)
        root.destroy()

    for column, (mode, params) in enumerate(DEFAULTS.items()):

        ttk.Button(
            frame,
            text=mode,
            width=16,
            command=lambda m=mode: choose(m),
        ).grid(row=1, column=column, padx=8, ipady=6)

        description = (
            f"F1 = {format_decimal(params.target_force)} N\n"
            f"L1 − L2 = {format_decimal(params.height_difference)} mm"
        )

        ttk.Label(
            frame,
            text=description,
            justify="center",
        ).grid(row=2, column=column, padx=8, pady=(6, 0))

    root.protocol("WM_DELETE_WINDOW", root.destroy)
    _center(root)
    root.mainloop()

    if not chosen:
        raise SystemExit("Kein Prüfmodus ausgewählt.")

    return chosen[0]


# ============================================================
# Generic form for numeric values
# ============================================================

def _ask_values(
    title: str,
    intro: str,
    fields: list[tuple[str, str, float, bool]],
) -> dict[str, float]:
    """
    Show a form with pre-filled numeric fields.

    fields: (key, label, initial value, must_be_positive)
            must_be_positive=False still forbids negative values.

    Returns a dict key -> value. Closing the window ends the program.
    """

    root = _new_root(title)
    result: dict[str, float] = {}

    frame = ttk.Frame(root, padding=16)
    frame.grid()

    ttk.Label(
        frame,
        text=intro,
        wraplength=420,
        justify="left",
    ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

    variables: dict[str, tuple[str, StringVar, bool]] = {}
    first_entry = None

    for row, (key, label, initial, positive) in enumerate(fields, start=1):

        ttk.Label(frame, text=label).grid(
            row=row, column=0, sticky="w", pady=3
        )

        variable = StringVar(value=format_decimal(initial))

        entry = ttk.Entry(
            frame,
            textvariable=variable,
            width=12,
            justify="right",
        )
        entry.grid(row=row, column=1, sticky="e", padx=(12, 0), pady=3)

        if first_entry is None:
            first_entry = entry

        variables[key] = (label, variable, positive)

    ttk.Label(
        frame,
        text="Dezimaltrennzeichen: Komma oder Punkt (z. B. 5,59 oder 5.59)",
        foreground="#666666",
    ).grid(row=len(fields) + 1, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def on_ok(_event=None) -> None:

        values: dict[str, float] = {}

        for key, (label, variable, positive) in variables.items():

            try:
                value = parse_decimal(variable.get())
            except ValueError:
                messagebox.showerror(
                    "Ungültige Eingabe",
                    f"„{variable.get()}“ ist keine gültige Zahl für:\n"
                    f"{label}\n\nBeispiele: 350 oder 5,59",
                    parent=root,
                )
                return

            if value < 0 or (positive and value == 0):
                messagebox.showerror(
                    "Ungültige Eingabe",
                    f"Der Wert für „{label}“ muss "
                    f"{'größer als 0' if positive else 'mindestens 0'} sein.",
                    parent=root,
                )
                return

            values[key] = value

        result.update(values)
        root.destroy()

    buttons = ttk.Frame(frame)
    buttons.grid(row=len(fields) + 2, column=0, columnspan=2, pady=(14, 0))

    ttk.Button(buttons, text="Übernehmen", command=on_ok).grid(
        row=0, column=0, padx=4
    )
    ttk.Button(buttons, text="Abbrechen", command=root.destroy).grid(
        row=0, column=1, padx=4
    )

    root.bind("<Return>", on_ok)
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    _center(root)

    if first_entry is not None:
        first_entry.focus_force()
        first_entry.select_range(0, "end")

    root.mainloop()

    if not result:
        raise SystemExit("Eingabe abgebrochen.")

    return result


# ============================================================
# Test parameters
# ============================================================

def ask_test_values(params: TestParameters) -> TestParameters:
    """Ask for the test force F1 and the height difference L1 − L2."""

    values = _ask_values(
        title=f"Prüfwerte – Modus {params.mode}",
        intro=(
            f"Prüfwerte für Modus {params.mode}.\n"
            "Die Standardwerte sind bereits eingetragen."
        ),
        fields=[
            ("target_force", "Prüfkraft F1 [N]", params.target_force, True),
            (
                "height_difference",
                "Wegdifferenz L1 − L2 [mm]",
                params.height_difference,
                True,
            ),
        ],
    )

    return replace(params, **values)


def _limits_text(params: TestParameters) -> str:
    return (
        f"L1 = {format_decimal(params.l1_nominal)} "
        f"± {format_decimal(params.l1_tolerance)} mm\n"
        f"F2 = {format_decimal(params.f2_nominal)} "
        f"± {format_decimal(params.f2_tolerance)} N"
    )


def ask_acceptance_limits(params: TestParameters) -> TestParameters:
    """
    Show the current acceptance limits and let the user decide
    whether to keep them or adjust them.
    """

    root = _hidden_root()

    adjust = messagebox.askyesno(
        f"Prüfgrenzen – Modus {params.mode}",
        f"Aktuelle Prüfgrenzen für Modus {params.mode}:\n\n"
        f"{_limits_text(params)}\n\n"
        "Möchten Sie diese Werte anpassen?\n\n"
        "Ja = Werte anpassen\n"
        "Nein = mit diesen Werten fortfahren",
        parent=root,
    )

    root.destroy()

    if not adjust:
        return params

    values = _ask_values(
        title=f"Prüfgrenzen – Modus {params.mode}",
        intro=(
            f"Prüfgrenzen für Modus {params.mode} anpassen.\n"
            "Ein Wert gilt als i. O., wenn er innerhalb "
            "Sollwert ± Toleranz liegt (Grenzen eingeschlossen)."
        ),
        fields=[
            ("l1_nominal", "L1 Sollwert [mm]", params.l1_nominal, True),
            ("l1_tolerance", "L1 Toleranz ± [mm]", params.l1_tolerance, False),
            ("f2_nominal", "F2 Sollwert [N]", params.f2_nominal, True),
            ("f2_tolerance", "F2 Toleranz ± [N]", params.f2_tolerance, False),
        ],
    )

    return replace(params, **values)


# ============================================================
# File and folder selection
# ============================================================

def select_excel_file() -> Path:
    """Open a file dialog and let the user choose an Excel file."""

    root = _hidden_root()

    file_path = askopenfilename(
        title="Messdatei auswählen",
        filetypes=[("Excel-Dateien", "*.xlsx")],
        parent=root,
    )

    root.destroy()

    if not file_path:
        raise SystemExit("Keine Datei ausgewählt.")

    return Path(file_path)


def select_export_folder() -> Path:
    """Ask the user where plots and results should be saved."""

    root = _hidden_root()

    folder_path = askdirectory(
        title="Wohin sollen die Diagramme und Ergebnisse gespeichert werden?",
        parent=root,
    )

    root.destroy()

    if not folder_path:
        raise SystemExit("Kein Exportordner ausgewählt.")

    return Path(folder_path)
