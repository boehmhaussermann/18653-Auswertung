"""All dialog windows shown to the user (texts are German)."""

import math
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from dataclasses import replace
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk
from tkinter.filedialog import askdirectory, askopenfilename

from src import theme
from src.config import DEFAULTS, TestParameters


APP_TITLE = "Auswertung 18651 / 18653"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
TOTAL_STEPS = 5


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
# Look and feel
# ============================================================

def enable_high_dpi() -> None:
    """Sharp (not blurry) windows on Windows high-resolution screens."""

    if sys.platform != "win32":
        return

    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001 - purely cosmetic
        pass


def _font_family(root: tk.Tk) -> str:
    families = set(tkfont.families(root))
    for family in ("Segoe UI", "Helvetica Neue", "Inter", "DejaVu Sans"):
        if family in families:
            return family
    return tkfont.nametofont("TkDefaultFont").actual("family")


def _apply_style(root: tk.Tk) -> str:
    """Configure a flat, modern ttk style. Returns the font family."""

    family = _font_family(root)

    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
        tkfont.nametofont(name).configure(family=family, size=10)

    root.configure(background=theme.BACKGROUND)

    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(
        ".",
        background=theme.BACKGROUND,
        foreground=theme.TEXT,
        font=(family, 10),
    )

    style.configure("Header.TFrame", background=theme.ACCENT)
    style.configure(
        "HeaderTitle.TLabel",
        background=theme.ACCENT,
        foreground="white",
        font=(family, 15, "bold"),
    )
    style.configure(
        "HeaderStep.TLabel",
        background=theme.ACCENT,
        foreground="#CFE3F1",
        font=(family, 9),
    )

    style.configure("Card.TFrame", background=theme.CARD)
    style.configure("Card.TLabel", background=theme.CARD)
    style.configure(
        "CardBold.TLabel",
        background=theme.CARD,
        font=(family, 10, "bold"),
    )
    style.configure(
        "Muted.TLabel",
        background=theme.CARD,
        foreground=theme.MUTED,
        font=(family, 9),
    )
    style.configure(
        "Error.TLabel",
        background=theme.CARD,
        foreground=theme.NOT_OK,
    )
    style.configure("Footer.TFrame", background=theme.BACKGROUND)

    style.configure(
        "Primary.TButton",
        background=theme.ACCENT,
        foreground="white",
        bordercolor=theme.ACCENT,
        lightcolor=theme.ACCENT,
        darkcolor=theme.ACCENT,
        focuscolor=theme.ACCENT,
        padding=(18, 7),
        font=(family, 10, "bold"),
    )
    style.map(
        "Primary.TButton",
        background=[("active", theme.ACCENT_HOVER)],
        lightcolor=[("active", theme.ACCENT_HOVER)],
        darkcolor=[("active", theme.ACCENT_HOVER)],
    )

    style.configure(
        "Secondary.TButton",
        background=theme.CARD,
        foreground=theme.TEXT,
        bordercolor=theme.BORDER,
        lightcolor=theme.CARD,
        darkcolor=theme.CARD,
        focuscolor=theme.CARD,
        padding=(18, 7),
    )
    style.map(
        "Secondary.TButton",
        background=[("active", theme.ACCENT_LIGHT)],
        bordercolor=[("active", theme.ACCENT)],
    )

    for name, border in (("TEntry", theme.BORDER), ("Invalid.TEntry", theme.NOT_OK)):
        style.configure(
            name,
            fieldbackground="white",
            bordercolor=border,
            lightcolor=border,
            darkcolor=border,
            padding=(8, 5),
        )
        style.map(
            name,
            bordercolor=[("focus", theme.ACCENT if name == "TEntry" else border)],
            lightcolor=[("focus", theme.ACCENT if name == "TEntry" else border)],
        )

    style.configure(
        "Accent.Horizontal.TProgressbar",
        background=theme.ACCENT,
        troughcolor=theme.ACCENT_LIGHT,
        bordercolor=theme.ACCENT_LIGHT,
        lightcolor=theme.ACCENT,
        darkcolor=theme.ACCENT,
        thickness=10,
    )

    return family


class _Window:
    """
    Window skeleton: coloured header with title and step,
    white content area, button bar at the bottom.
    """

    def __init__(self, title: str, step: int | None = None) -> None:

        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.resizable(False, False)
        self.family = _apply_style(self.root)

        self.root.attributes("-topmost", True)
        self.root.after(400, lambda: self.root.attributes("-topmost", False))

        self._add_brand_bar()

        header = ttk.Frame(self.root, style="Header.TFrame", padding=(24, 16))
        header.pack(fill="x")

        if step is not None:
            ttk.Label(
                header,
                text=f"SCHRITT {step} VON {TOTAL_STEPS}",
                style="HeaderStep.TLabel",
            ).pack(anchor="w")

        ttk.Label(header, text=title, style="HeaderTitle.TLabel").pack(anchor="w")

        self.body = ttk.Frame(self.root, style="Card.TFrame", padding=(24, 20))
        self.body.pack(fill="both", expand=True)

        tk.Frame(self.root, height=1, background=theme.BORDER).pack(fill="x")

        self.footer = ttk.Frame(self.root, style="Footer.TFrame", padding=(24, 12))
        self.footer.pack(fill="x")

        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _add_brand_bar(self) -> None:
        """White bar with the company logo, shown in every window."""

        bar = tk.Frame(self.root, background="white", padx=24, pady=12)
        bar.pack(fill="x")

        # Larger image on high-resolution screens (> 120 dpi)
        high_dpi = self.root.winfo_fpixels("1i") > 120
        logo_file = ASSETS / ("logo@2x.png" if high_dpi else "logo.png")

        try:
            self.logo = tk.PhotoImage(file=str(logo_file))
            tk.Label(bar, image=self.logo, background="white").pack(side="left")

            self.icon = tk.PhotoImage(file=str(ASSETS / "icon.png"))
            self.root.iconphoto(False, self.icon)
        except tk.TclError:
            # Logo missing: still usable, show the name instead
            tk.Label(
                bar,
                text="HÄUSSERMANN",
                font=(self.family, 14),
                foreground=theme.TEXT,
                background="white",
            ).pack(side="left")

        tk.Label(
            bar,
            text=APP_TITLE,
            font=(self.family, 9),
            foreground=theme.MUTED,
            background="white",
        ).pack(side="right")

    def add_button(self, text: str, command, primary: bool = False) -> ttk.Button:
        button = ttk.Button(
            self.footer,
            text=text,
            command=command,
            style="Primary.TButton" if primary else "Secondary.TButton",
            cursor="hand2",
        )
        button.pack(side="right", padx=(8, 0))
        return button

    def close(self) -> None:
        self.root.destroy()

    def run(self) -> None:
        self.root.update_idletasks()
        width = max(self.root.winfo_reqwidth(), 460)
        height = self.root.winfo_reqheight()
        x = (self.root.winfo_screenwidth() - width) // 2
        y = (self.root.winfo_screenheight() - height) // 3
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        self.root.mainloop()


def _hidden_root() -> tk.Tk:
    """Invisible root window for the system file dialogs."""

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    return root


# ============================================================
# Step 1: mode selection
# ============================================================

def select_mode() -> str:
    """Let the user choose between the test modes (cards)."""

    window = _Window("Welche Prüfung soll ausgewertet werden?", step=1)
    chosen: list[str] = []

    def choose(mode: str) -> None:
        chosen.append(mode)
        window.close()

    cards = ttk.Frame(window.body, style="Card.TFrame")
    cards.pack(anchor="center")

    for column, (mode, params) in enumerate(DEFAULTS.items()):

        card = tk.Frame(
            cards,
            background=theme.CARD,
            highlightthickness=1,
            highlightbackground=theme.BORDER,
            cursor="hand2",
            padx=26,
            pady=16,
        )
        card.grid(row=0, column=column, padx=(0 if column == 0 else 12, 0), sticky="nsew")

        labels = [
            tk.Label(
                card,
                text=mode,
                font=(window.family, 20, "bold"),
                foreground=theme.ACCENT,
                background=theme.CARD,
            ),
            tk.Label(
                card,
                text=(
                    f"F1 = {format_decimal(params.target_force)} N\n"
                    f"L1 − L2 = {format_decimal(params.height_difference)} mm"
                ),
                font=(window.family, 10),
                foreground=theme.MUTED,
                background=theme.CARD,
                justify="center",
            ),
            tk.Label(
                card,
                text=f"Taste {column + 1}",
                font=(window.family, 8),
                foreground=theme.MUTED,
                background=theme.CARD,
            ),
        ]

        for label in labels:
            label.pack()

        def set_hover(active: bool, card=card, labels=labels) -> None:
            background = theme.ACCENT_LIGHT if active else theme.CARD
            card.configure(
                background=background,
                highlightbackground=theme.ACCENT if active else theme.BORDER,
            )
            for label in labels:
                label.configure(background=background)

        for widget in (card, *labels):
            widget.bind("<Button-1>", lambda _e, m=mode: choose(m))
            widget.bind("<Enter>", lambda _e, h=set_hover: h(True))
            widget.bind("<Leave>", lambda _e, h=set_hover: h(False))

        window.root.bind(str(column + 1), lambda _e, m=mode: choose(m))

    window.add_button("Abbrechen", window.close)
    window.run()

    if not chosen:
        raise SystemExit("Kein Prüfmodus ausgewählt.")

    return chosen[0]


# ============================================================
# Generic form for numeric values
# ============================================================

def _ask_values(
    title: str,
    step: int,
    intro: str,
    fields: list[tuple[str, str, str, float, bool]],
) -> dict[str, float]:
    """
    Show a form with pre-filled numeric fields.

    fields: (key, label, unit, initial value, must_be_positive)
            must_be_positive=False still forbids negative values.

    Returns a dict key -> value. Cancelling ends the program.
    """

    window = _Window(title, step=step)
    result: dict[str, float] = {}

    ttk.Label(
        window.body,
        text=intro,
        style="Muted.TLabel",
        wraplength=420,
        justify="left",
    ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 14))

    entries: dict[str, tuple[str, tk.StringVar, bool, ttk.Entry]] = {}

    for row, (key, label, unit, initial, positive) in enumerate(fields, start=1):

        ttk.Label(window.body, text=label, style="Card.TLabel").grid(
            row=row, column=0, sticky="w", pady=4
        )

        variable = tk.StringVar(value=format_decimal(initial))

        entry = ttk.Entry(
            window.body,
            textvariable=variable,
            width=10,
            justify="right",
            font=(window.family, 11),
        )
        entry.grid(row=row, column=1, sticky="e", padx=(24, 6), pady=4)

        ttk.Label(window.body, text=unit, style="Muted.TLabel", width=3).grid(
            row=row, column=2, sticky="w"
        )

        entries[key] = (label, variable, positive, entry)

    hint = ttk.Label(
        window.body,
        text="Komma oder Punkt möglich, z. B. 5,59 oder 5.59",
        style="Muted.TLabel",
    )
    hint.grid(row=len(fields) + 1, column=0, columnspan=3, sticky="w", pady=(12, 0))

    error_label = ttk.Label(window.body, text="", style="Error.TLabel")
    error_label.grid(row=len(fields) + 2, column=0, columnspan=3, sticky="w")

    def show_error(entry: ttk.Entry, message: str) -> None:
        entry.configure(style="Invalid.TEntry")
        entry.focus_set()
        entry.select_range(0, "end")
        error_label.configure(text=message)

    def on_ok(_event=None) -> None:

        values: dict[str, float] = {}

        for _label, _variable, _positive, entry in entries.values():
            entry.configure(style="TEntry")

        for key, (label, variable, positive, entry) in entries.items():

            try:
                value = parse_decimal(variable.get())
            except ValueError:
                show_error(entry, f"„{variable.get()}“ ist keine gültige Zahl ({label}).")
                return

            if value < 0 or (positive and value == 0):
                limit = "größer als 0" if positive else "mindestens 0"
                show_error(entry, f"{label} muss {limit} sein.")
                return

            values[key] = value

        result.update(values)
        window.close()

    window.add_button("Weiter", on_ok, primary=True)
    window.add_button("Abbrechen", window.close)
    window.root.bind("<Return>", on_ok)
    window.root.bind("<Escape>", lambda _e: window.close())

    first_entry = next(iter(entries.values()))[3]
    first_entry.focus_force()
    first_entry.select_range(0, "end")

    window.run()

    if not result:
        raise SystemExit("Eingabe abgebrochen.")

    return result


# ============================================================
# Step 2 + 3: test values and acceptance limits
# ============================================================

def ask_test_values(params: TestParameters) -> TestParameters:
    """Ask for the test force F1 and the height difference L1 − L2."""

    values = _ask_values(
        title=f"Prüfwerte · Modus {params.mode}",
        step=2,
        intro=(
            "Die Standardwerte sind bereits eingetragen. "
            "Mit „Weiter“ (oder Enter) übernehmen."
        ),
        fields=[
            ("target_force", "Prüfkraft F1", "N", params.target_force, True),
            (
                "height_difference",
                "Wegdifferenz L1 − L2",
                "mm",
                params.height_difference,
                True,
            ),
        ],
    )

    return replace(params, **values)


def ask_acceptance_limits(params: TestParameters) -> TestParameters:
    """
    Show the current acceptance limits and let the user decide
    whether to keep them or adjust them.
    """

    window = _Window(f"Prüfgrenzen · Modus {params.mode}", step=3)
    decision: list[str] = []

    ttk.Label(
        window.body,
        text="Eine Probe ist i. O., wenn beide Werte innerhalb der Grenzen liegen:",
        style="Muted.TLabel",
    ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))

    limits = [
        ("L1", params.l1_nominal, params.l1_tolerance, "mm"),
        ("F2", params.f2_nominal, params.f2_tolerance, "N"),
    ]

    for row, (name, nominal, tolerance, unit) in enumerate(limits, start=1):

        ttk.Label(window.body, text=name, style="CardBold.TLabel").grid(
            row=row, column=0, sticky="w", pady=3
        )
        ttk.Label(
            window.body,
            text=f"{format_decimal(nominal)} ± {format_decimal(tolerance)} {unit}",
            style="Card.TLabel",
            font=(window.family, 12),
        ).grid(row=row, column=1, sticky="w", padx=(24, 0), pady=3)
        ttk.Label(
            window.body,
            text=(
                f"({format_decimal(nominal - tolerance)} … "
                f"{format_decimal(nominal + tolerance)} {unit})"
            ),
            style="Muted.TLabel",
        ).grid(row=row, column=2, sticky="w", padx=(16, 0), pady=3)

    def decide(choice: str) -> None:
        decision.append(choice)
        window.close()

    window.add_button("Weiter", lambda: decide("keep"), primary=True)
    window.add_button("Grenzen anpassen", lambda: decide("adjust"))
    window.root.bind("<Return>", lambda _e: decide("keep"))
    window.run()

    if not decision:
        raise SystemExit("Abgebrochen.")

    if decision[0] == "keep":
        return params

    values = _ask_values(
        title=f"Prüfgrenzen anpassen · Modus {params.mode}",
        step=3,
        intro=(
            "Ein Wert ist i. O., wenn er innerhalb Sollwert ± Toleranz "
            "liegt (Grenzen eingeschlossen). Die Änderung gilt nur für "
            "diesen Durchlauf."
        ),
        fields=[
            ("l1_nominal", "L1 Sollwert", "mm", params.l1_nominal, True),
            ("l1_tolerance", "L1 Toleranz ±", "mm", params.l1_tolerance, False),
            ("f2_nominal", "F2 Sollwert", "N", params.f2_nominal, True),
            ("f2_tolerance", "F2 Toleranz ±", "N", params.f2_tolerance, False),
        ],
    )

    return replace(params, **values)


# ============================================================
# Step 4 + 5: file and folder selection (system dialogs)
# ============================================================

def select_excel_file() -> Path:
    """Open a file dialog and let the user choose an Excel file."""

    root = _hidden_root()

    file_path = askopenfilename(
        title=f"Schritt 4 von {TOTAL_STEPS} – Messdatei auswählen",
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
        title=(
            f"Schritt 5 von {TOTAL_STEPS} – Wohin sollen Diagramme, "
            "Berichte und Ergebnisse gespeichert werden?"
        ),
        parent=root,
    )

    root.destroy()

    if not folder_path:
        raise SystemExit("Kein Exportordner ausgewählt.")

    return Path(folder_path)


# ============================================================
# Final summary
# ============================================================

def _open_folder(folder: Path) -> None:
    if sys.platform == "win32":
        os.startfile(folder)  # noqa: S606 - opens Explorer
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(folder)])
    else:
        subprocess.Popen(["xdg-open", str(folder)])


def show_summary(
    export_folder: Path,
    total: int,
    passed: int,
    failed: int,
    unclear: int,
    created: list[Path],
    problems: list[str],
    notes: list[str] | None = None,
) -> None:
    """Show the result counts and created files after the evaluation."""

    window = _Window("Auswertung abgeschlossen")

    counts = ttk.Frame(window.body, style="Card.TFrame")
    counts.pack(fill="x", pady=(0, 16))

    tiles = [
        (total, "Proben", theme.ACCENT, theme.ACCENT_LIGHT),
        (passed, "i. O.", theme.OK, theme.OK_LIGHT),
        (failed, "n. i. O.", theme.NOT_OK, theme.NOT_OK_LIGHT),
    ]
    if unclear:
        tiles.append((unclear, "prüfen", theme.WARN, theme.WARN_LIGHT))

    for column, (number, text, colour, background) in enumerate(tiles):
        tile = tk.Frame(counts, background=background, padx=22, pady=10)
        tile.grid(row=0, column=column, padx=(0 if column == 0 else 10, 0), sticky="nsew")
        counts.columnconfigure(column, weight=1)

        tk.Label(
            tile,
            text=str(number),
            font=(window.family, 22, "bold"),
            foreground=colour,
            background=background,
        ).pack()
        tk.Label(
            tile,
            text=text,
            font=(window.family, 9),
            foreground=colour,
            background=background,
        ).pack()

    ttk.Label(window.body, text="Erstellt:", style="CardBold.TLabel").pack(anchor="w")

    for path in created:
        ttk.Label(
            window.body,
            text=f"•  {path.name}{'/' if path.is_dir() else ''}",
            style="Card.TLabel",
        ).pack(anchor="w")

    for problem in problems:
        ttk.Label(
            window.body,
            text=f"⚠  {problem}",
            style="Error.TLabel",
            wraplength=440,
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

    for note in notes or []:
        tk.Label(
            window.body,
            text=f"⚠  {note}",
            foreground=theme.WARN,
            background=theme.CARD,
            font=(window.family, 10),
            wraplength=440,
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

    def open_and_close() -> None:
        _open_folder(export_folder)
        window.close()

    window.add_button("Ordner öffnen", open_and_close, primary=True)
    window.add_button("Schließen", window.close)
    window.root.bind("<Return>", lambda _e: open_and_close())
    window.root.bind("<Escape>", lambda _e: window.close())
    window.run()


# ============================================================
# Loading screen
# ============================================================

def run_with_progress(task):
    """
    Run task(report) in a background thread while showing a
    loading window. task calls report(done, total, text) to update
    the progress bar (total=0: unknown duration).

    Returns the task's return value; re-raises its exception.
    """

    window = _Window("Auswertung läuft …")

    status = ttk.Label(
        window.body,
        text="Messdatei wird gelesen …",
        style="Card.TLabel",
        font=(window.family, 11),
    )
    status.pack(anchor="w")

    bar = ttk.Progressbar(
        window.body,
        mode="indeterminate",
        length=440,
        style="Accent.Horizontal.TProgressbar",
    )
    bar.pack(fill="x", pady=(12, 6))
    bar.start(12)

    counter = ttk.Label(window.body, text="", style="Muted.TLabel")
    counter.pack(anchor="e")

    ttk.Label(
        window.footer,
        text=(
            "Bitte warten. Je nach Anzahl der Proben kann das einige "
            "Minuten dauern.\nDas Ergebnis erscheint danach automatisch."
        ),
        foreground=theme.MUTED,
        justify="left",
    ).pack(anchor="w")

    messages: queue.Queue = queue.Queue()
    outcome: list = []

    def report(done: int, total: int, text: str) -> None:
        messages.put(("progress", done, total, text))

    def worker() -> None:
        try:
            messages.put(("done", task(report)))
        except BaseException as error:  # noqa: BLE001 - passed to main thread
            messages.put(("error", error))

    def poll() -> None:
        try:
            while True:
                message = messages.get_nowait()

                if message[0] != "progress":
                    outcome.append(message)
                    bar.stop()
                    window.close()
                    return

                _, done, total, text = message
                status.configure(text=text)

                if total:
                    if str(bar.cget("mode")) != "determinate":
                        bar.stop()
                        bar.configure(mode="determinate", maximum=total)
                    bar.configure(value=done)
                    counter.configure(text=f"{round(100 * done / total)} %")

        except queue.Empty:
            pass

        window.root.after(100, poll)

    # The window cannot be closed while the evaluation is running.
    window.root.protocol("WM_DELETE_WINDOW", lambda: None)

    threading.Thread(target=worker, daemon=True).start()
    window.root.after(100, poll)
    window.run()

    kind, value = outcome[0]
    if kind == "error":
        raise value
    return value


def show_error(message: str) -> None:
    """Simple error window (also used when something unexpected fails)."""

    window = _Window("Es ist ein Fehler aufgetreten")

    tk.Label(
        window.body,
        text=message,
        foreground=theme.TEXT,
        background=theme.CARD,
        font=(window.family, 10),
        wraplength=460,
        justify="left",
    ).pack(anchor="w")

    window.add_button("Schließen", window.close, primary=True)
    window.root.bind("<Return>", lambda _e: window.close())
    window.run()
