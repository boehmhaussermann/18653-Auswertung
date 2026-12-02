# Auswertung 18651 / 18653

Dieses Programm wertet Kraft-Weg-Messungen aus Excel-Dateien aus und prüft,
ob die Proben die Vorgaben nach **18651** oder **18653** erfüllen.
Pro Probe (= Tabellenblatt) entstehen ein Diagramm und eine Zeile in einer
Ergebnistabelle mit der Bewertung **i. O.** / **n. i. O.**

Sie müssen nicht programmieren können, um das Programm zu benutzen.
Wenn Sie nur damit arbeiten wollen, reichen die Abschnitte
[Installation](#installation) und [Bedienung](#bedienung).

---

## Inhalt

1. [Was das Programm berechnet](#was-das-programm-berechnet)
2. [Prüfmodi und Standardwerte](#prüfmodi-und-standardwerte)
3. [Aufbau der Excel-Messdatei](#aufbau-der-excel-messdatei)
4. [Installation](#installation)
5. [Bedienung](#bedienung)
6. [Ergebnisse](#ergebnisse)
7. [Häufige Probleme](#häufige-probleme)
8. [Für Entwickler: Aufbau des Codes](#für-entwickler-aufbau-des-codes)

---

## Was das Programm berechnet

Für jedes Tabellenblatt der Excel-Datei:

1. **Letzten Zyklus finden.** Ein Lastzyklus beginnt, wenn die Kraft über
   10 N steigt. Ausgewertet wird nur der **letzte** Zyklus der Messung.
2. **Mittelwertkurve bilden.** Der letzte Zyklus wird am tiefsten Punkt
   (kleinster Weg) in **Belastung** und **Entlastung** geteilt. Beide Kurven
   werden auf gleiche Wegpunkte umgerechnet (interpoliert) und gemittelt:
   `Mittelwert = (Kraft Belastung + Kraft Entlastung) / 2`.
   Dadurch wird die Hysterese herausgemittelt.
3. **L1 bestimmen.** Auf der Mittelwertkurve werden alle Stellen gesucht, an
   denen die Kraft genau der **Prüfkraft F1** entspricht (z. B. 350 N).
   Gibt es mehrere Treffer, gilt der mit dem **größten Weg** als L1.
4. **L2 und F2 bestimmen.** `L2 = L1 − Wegdifferenz` (z. B. 5,59 mm).
   F2 ist die Kraft der Mittelwertkurve an der Stelle L2.
5. **Prüfen.**
   - L1 muss innerhalb **L1-Sollwert ± Toleranz** liegen.
   - F2 muss innerhalb **F2-Sollwert ± Toleranz** liegen.
   - Werte genau auf der Grenze gelten als i. O.
   - Das Gesamtergebnis ist nur i. O., wenn **beide** Prüfungen i. O. sind.
6. **Zusatzinformation:** Fmax und Fmin sind die größte und kleinste
   *gemessene* Kraft (Rohdaten von Belastung **und** Entlastung) zwischen
   L2 und L1. „Fmax-Fmin“ ist deren Differenz. Diese Werte fließen **nicht**
   in die i. O./n. i. O.-Bewertung ein.

### Messbereich und das Ergebnis „prüfen“

Der **Messbereich** ist der Wegbereich, in dem die Mittelwertkurve existiert:

- **unten:** der tiefste Punkt, den die Maschine im letzten Zyklus
  angefahren hat (größte Stauchung),
- **oben:** der Beginn des Zyklus (Kraft über 10 N).

F2 kann nur innerhalb dieses Bereichs abgelesen werden. Liegt
`L2 = L1 − Wegdifferenz` **unter dem tiefsten Messpunkt**, gibt es dort keine
Messwerte. Hochrechnen (Extrapolieren) wäre geraten, daher wird F2 als
„nicht bestimmbar“ geführt. Alle anderen Werte (L1, L2, Fmax, Fmin) werden
trotzdem ausgegeben, aber als **unsicher** markiert (`*` im Bericht, Spalte
„Werte unsicher“ in der CSV), mit Begründung in „Bemerkung“.

Typische Ursachen, die das Programm unterscheidet:

| Ursache | Erkennung | Bedeutung |
|---|---|---|
| **L1 zu niedrig** | L1 liegt unter der L1-Prüfgrenze | Die Probe erreicht F1 erst bei zu kleinem Weg. Dadurch rutscht L2 nach unten, ggf. sogar ins Negative. Ergebnis **n. i. O.**, weil L1 schon durchfällt. |
| **Prüfweg zu kurz** | L1 ist in Ordnung, L2 trotzdem unter dem tiefsten Messpunkt | Die Maschine ist nicht weit genug gefahren. Die Probe kann nicht vollständig bewertet werden: Ergebnis **prüfen**. Die Messung muss mindestens bis L2 gehen (Modus 18653 mit Sollwerten: ca. 1,3 mm, Modus 18651: ca. 0,9 mm). |

Mögliche Ergebnisse je Probe also: **i. O.**, **n. i. O.** oder
**prüfen** (nicht entscheidbar, Messung kontrollieren/wiederholen).

Im Diagramm wird L2 dann als **orange gestrichelte Linie** eingezeichnet,
damit sichtbar ist, wie weit L2 vom gemessenen Bereich entfernt liegt.

## Prüfmodi und Standardwerte

| Wert                         | Modus 18651   | Modus 18653    |
|------------------------------|---------------|----------------|
| Prüfkraft F1                 | 165 N         | 350 N          |
| Wegdifferenz L1 − L2         | 5 mm          | 5,59 mm        |
| Prüfgrenze L1                | 5,9 ± 0,5 mm  | 6,9 ± 0,5 mm   |
| Prüfgrenze F2                | 225 ± 25 N    | 650 ± 25 N     |

Alle Werte lassen sich beim Programmstart für den aktuellen Durchlauf ändern
(siehe [Bedienung](#bedienung)). Dauerhaft geändert werden die Standardwerte
in der Datei `src/config.py`.

Zahlen können mit **Komma oder Punkt** eingegeben werden (`5,59` oder `5.59`).

## Aufbau der Excel-Messdatei

- Dateiformat `.xlsx`
- Eine Probe pro Tabellenblatt; alle Blätter werden ausgewertet.
- Zeilen 1–3: Kopfdaten (werden ignoriert)
- Ab Zeile 4: Messwerte
  - **Spalte A:** Weg in mm
  - **Spalte B:** Kraft in N
- Tabellenblätter mit weniger als 100 gültigen Messwerten (z. B. Info-Blätter)
  werden übersprungen.
- Dezimalkomma und Dezimalpunkt in den Messwerten sind beide in Ordnung.

---

## Installation

Die Installation ist nur **einmal pro Computer** nötig. Die Anleitung ist
für Windows geschrieben.

### Schritt 1: Python installieren

> **Was passiert ohne Python?** Das Programm kann nicht laufen. `start.bat`
> erkennt das und zeigt eine Anleitung an. Danach öffnet es die
> Python-Downloadseite im Browser. Es wird nichts verändert oder installiert,
> bis Python vorhanden ist.

Python ist die Programmiersprache, in der das Programm geschrieben ist.
Sie wird einmalig installiert, ähnlich wie jedes andere Programm.

1. Öffnen Sie <https://www.python.org/downloads/> im Browser.
2. Klicken Sie auf den gelben Knopf **„Download Python 3.x.x“**.
3. Starten Sie die heruntergeladene Datei.
4. **Wichtig:** Setzen Sie im ersten Fenster unten den Haken bei
   **„Add python.exe to PATH“**.
5. Klicken Sie auf **„Install Now“** und warten Sie, bis die Installation
   fertig ist. Danach können Sie das Fenster schließen.

> Falls Sie keine Rechte zum Installieren haben, wenden Sie sich an die IT.
> Python ist kostenlos und weit verbreitet.

### Schritt 2: Programm von GitHub herunterladen

Der Programmcode ist auf **GitHub** gespeichert. GitHub ist eine Webseite, auf
der Programmcode abgelegt und versioniert wird, ähnlich wie ein gemeinsames
Netzlaufwerk mit Änderungsverlauf.

Das Projekt ist **privat**: Nur freigeschaltete Personen können es sehen.
Sie brauchen deshalb

- ein (kostenloses) GitHub-Konto, Anmeldung unter <https://github.com/login>, und
- eine Freigabe für dieses Projekt. Bitten Sie die verantwortliche Person,
  Ihren GitHub-Benutzernamen einzuladen. Die Einladung kommt per E-Mail und
  muss einmal angenommen werden.

Ohne Anmeldung und Freigabe zeigt GitHub für das Projekt nur
„404 – Page not found“ an. Das ist kein Fehler, sondern der Zugriffsschutz.

1. Melden Sie sich bei GitHub an und öffnen Sie
   <https://github.com/boehmhaussermann/18653-Auswertung>.
2. Klicken Sie oben rechts über der Dateiliste auf den grünen Knopf
   **„Code“**.
3. Wählen Sie ganz unten **„Download ZIP“**.
4. Öffnen Sie den Ordner „Downloads“, klicken Sie mit der rechten Maustaste
   auf die ZIP-Datei und wählen Sie **„Alle extrahieren …“**.
5. Verschieben Sie den entpackten Ordner an einen festen Ort, z. B.
   `Dokumente\Auswertung-18653`. Am besten nicht auf ein Netzlaufwerk.

### Schritt 3: Programm starten

Doppelklicken Sie im Programmordner auf **`start.bat`**.

- Beim **ersten Start** richtet das Programm sich selbst ein und lädt die
  benötigten Zusatzpakete aus dem Internet. Dabei ist ein schwarzes
  Konsolenfenster zu sehen. Das dauert einige Minuten. Danach startet das
  Programm automatisch.
- Ab dem zweiten Start geht es sofort los, **ohne Konsolenfenster**: Es
  erscheinen nur die Programmfenster.
- Zur Fehlersuche kann das Programm mit allen Ausgaben im Konsolenfenster
  gestartet werden: im Programmordner in die Adresszeile des Explorers
  `cmd` eingeben, Enter drücken, dann `start.bat konsole` eingeben.

> Falls Windows „Der Computer wurde durch Windows geschützt“ anzeigt:
> auf **„Weitere Informationen“** und dann **„Trotzdem ausführen“** klicken.

### Programm aktualisieren

Wenn es eine neue Version gibt: Schritt 2 erneut ausführen und den alten
Ordner durch den neuen ersetzen. Die Einrichtung beim ersten Start läuft
dann noch einmal.

### Für Kolleginnen und Kollegen mit Git-/Python-Erfahrung

```bash
git clone https://github.com/boehmhaussermann/18653-Auswertung.git
```

```bash
cd 18653-Auswertung
```

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

```bash
python main.py
```

Unter Linux/macOS heißt der Aktivierungsbefehl `source .venv/bin/activate`;
dort muss ggf. Tkinter zusätzlich installiert werden (z. B. `python3-tk`).

---

## Bedienung

Nach dem Start (Doppelklick auf `start.bat`) erscheinen nacheinander folgende
Fenster.

Oben in jedem Fenster steht, bei welchem der fünf Schritte Sie sind.

1. **Prüfmodus wählen:** Karte **18651** oder **18653** anklicken
   (oder Taste **1** bzw. **2** drücken).
2. **Prüfwerte:** Prüfkraft F1 und Wegdifferenz L1 − L2 sind mit den
   Standardwerten des Modus vorausgefüllt. Normalerweise einfach
   **„Weiter“** klicken (oder Enter drücken). Bei Bedarf Werte ändern.
   Ungültige Eingaben werden rot markiert und direkt im Fenster erklärt.
3. **Prüfgrenzen:** Das Programm zeigt die aktuellen Grenzen für L1 und F2.
   - **Weiter** = mit diesen Grenzen weitermachen (Normalfall)
   - **Grenzen anpassen** = es öffnet sich ein Fenster, in dem Sollwerte
     und Toleranzen geändert werden können.
4. **Messdatei auswählen** (`.xlsx`).
5. **Exportordner auswählen:** Dorthin werden Berichte, Diagramme und
   Ergebnistabelle gespeichert.
6. **Auswertung läuft:** Ein Fenster mit Fortschrittsbalken zeigt, welche
   Probe gerade ausgewertet wird (einige Sekunden bis wenige Minuten, je
   nach Anzahl der Proben). Bitte warten, das Fenster schließt sich selbst.
7. Danach erscheint das Fenster **„Auswertung abgeschlossen“** mit der
   Anzahl der Proben, i. O., n. i. O. und ggf. „prüfen“, einem Hinweis auf
   unsichere Werte sowie den erstellten Dateien. **„Ordner öffnen“** zeigt
   den Exportordner im Explorer.

Tritt ein unerwarteter Fehler auf, erscheint ein Fenster mit dem Hinweis auf
die Datei `fehler.log` im Programmordner. Diese Datei bitte zusammen mit der
Messdatei an die zuständige Person weitergeben.

Geänderte Werte gelten nur für diesen einen Durchlauf. Beim nächsten Start
sind wieder die Standardwerte eingetragen.

„Abbrechen“ oder Schließen eines Fensters beendet das Programm, ohne etwas
zu speichern.

## Ergebnisse

Im gewählten Exportordner entstehen:

- **`Bericht_<Modus>.pdf`** – Prüfbericht auf Deutsch (intern):
  - Seite 1: Datum, Messdatei, Prüfparameter und -grenzen, Anzahl
    Proben / i. O. / n. i. O., kurze Beschreibung der Auswertungsmethode
    und die **Ergebnistabelle** (i. O. grün, n. i. O. rot). Bei vielen
    Proben wird die Tabelle auf den folgenden Seiten fortgesetzt.
  - Bemerkungen zu Proben, die nicht auswertbar waren.
  - Danach eine Seite pro Probe mit Diagramm und Ergebniszeile.
- **`Report_<Modus>.pdf`** – derselbe Bericht auf Englisch **für Kunden**:
  Proben heißen „Sample 1, 2, …“, Bewertung „Pass“/„Fail“, Dezimalpunkt.
  Interne Blatt- und Dateinamen erscheinen darin nicht.
- **`Ergebnisübersicht_<Modus>.csv`**: eine Zeile pro Tabellenblatt.
  Öffnet sich per Doppelklick in Excel (Trennzeichen Semikolon,
  Dezimalkomma).

  | Spalte          | Bedeutung                                              |
  |-----------------|--------------------------------------------------------|
  | Blatt           | Name des Tabellenblatts                                |
  | Sample (EN)     | Nummer n im englischen Diagramm „Sample n“             |
  | L1 [mm]         | Weg, an dem die Mittelwertkurve F1 erreicht            |
  | F1 [N]          | Prüfkraft (Eingabewert)                                |
  | L2 [mm]         | L1 − Wegdifferenz                                      |
  | F2 [N]          | Kraft der Mittelwertkurve bei L2                       |
  | Fmax / Fmin [N] | größte / kleinste gemessene Kraft zwischen L2 und L1   |
  | Fmax-Fmin [N]   | Differenz Fmax − Fmin                                  |
  | Prüfung L1      | i. O. / n. i. O.                                       |
  | Prüfung F2      | i. O. / n. i. O.                                       |
  | Messbereich von / bis [mm] | tiefster bzw. höchster Weg der Mittelwertkurve |
  | Ergebnis        | i. O. / n. i. O. / prüfen (siehe [Messbereich](#messbereich-und-das-ergebnis-prüfen)) |
  | Werte unsicher  | „ja“, wenn Werte möglicherweise falsch sind            |
  | Bemerkung       | Grund, falls eine Probe nicht (vollständig) auswertbar war |

  **Achtung:** Vorhandene Dateien mit gleichem Namen (CSV, Berichte,
  Diagramme) werden überschrieben. Ist eine Datei gerade geöffnet (Excel,
  PDF-Viewer), kann sie nicht gespeichert werden; das Programm meldet das
  im Abschlussfenster. Datei schließen und erneut auswerten.

- Unterordner **`Diagramme_DE`**: ein Diagramm pro Probe auf Deutsch
  (`<Blattname>_Auswertung_<Modus>.png`) für den internen Gebrauch.
- Unterordner **`Diagrams_EN`**: dasselbe Diagramm komplett auf Englisch
  (Dezimalpunkt) zur Weitergabe an Kunden. Titel ist immer
  **„Sample 1“, „Sample 2“, …** in der Reihenfolge der ausgewerteten
  Tabellenblätter; Dateiname `Sample_<n>_Evaluation_<Modus>.png`.
  Interne Blattnamen erscheinen dort also nicht. Welches Blatt zu welcher
  Sample-Nummer gehört, steht in der CSV-Spalte **„Sample (EN)“**.

  Beide Diagramme zeigen Belastungs-, Entlastungs- und Mittelwertkurve;
  L1/F1 und L2/F2 sind als Punkte markiert, die gesuchte Prüfkraft F1 als
  waagerechte gepunktete Linie. Die i. O./n. i. O.-Bewertung
  steht **nicht** in den PNG-Diagrammen, sondern in der CSV-Datei und in
  den PDF-Berichten.

  Übersprungene Blätter (z. B. Infoblätter) erhalten keine Sample-Nummer.

- **`Protokoll_<Modus>.txt`**: alle Ausgaben der Auswertung (Parameter,
  Zwischenschritte, Ergebnistabelle). Hilfreich bei Rückfragen.

## Häufige Probleme

| Meldung / Problem | Ursache und Lösung |
|---|---|
| „Python (Version 3.10 oder neuer) wurde nicht gefunden“ | Python nicht installiert, zu alt, oder Haken „Add python.exe to PATH“ vergessen. `start.bat` öffnet dann automatisch die Python-Downloadseite. Python installieren (mit Haken), danach `start.bat` erneut starten. |
| GitHub zeigt „404 – Page not found“ | Nicht angemeldet oder keine Freigabe für das private Projekt, siehe Installation, Schritt 2. |
| Programm startet nach Python-Update nicht mehr | Ordner `.venv` im Programmordner löschen, `start.bat` erneut starten (richtet sich neu ein). |
| Fehler bei der ersten Einrichtung | Meist fehlende Internetverbindung oder Firmen-Proxy. Ordner `.venv` im Programmordner löschen, `start.bat` erneut starten. Bei Proxy-Problemen IT fragen. |
| „Kein Schnittpunkt mit … N gefunden“ | Die Mittelwertkurve erreicht die Prüfkraft F1 nicht. Prüfkraft und Messung kontrollieren. Die Probe wird als n. i. O. mit Bemerkung geführt. |
| „L2 … liegt unter dem tiefsten Messpunkt“ / Ergebnis „prüfen“ | Siehe [Messbereich und das Ergebnis „prüfen“](#messbereich-und-das-ergebnis-prüfen). Ursache steht in der Bemerkung: L1 zu niedrig oder Prüfweg zu kurz. |
| Nach Doppelklick auf `start.bat` passiert nichts | `start.bat konsole` starten (siehe Installation, Schritt 3) und die Meldungen ansehen, oder `fehler.log` im Programmordner prüfen. |
| „Kein Zyklusstart bei 10 N gefunden“ | Die Kraft steigt im Blatt nie über 10 N. Richtige Datei/Spalten? |
| „Überspringe Blatt: …“ | Blatt enthält weniger als 100 gültige Messwerte (z. B. Infoblatt). Normal. |
| Umlaute in der CSV falsch | Datei per Doppelklick öffnen, nicht über „Text importieren“ mit falscher Kodierung. |

---

## Für Entwickler: Aufbau des Codes

```
main.py                 Ablauf: Dialoge → Auswertung je Blatt → Ausgabe
start.bat               Start per Doppelklick (richtet .venv beim 1. Start ein)
requirements.txt        benötigte Python-Pakete
src/config.py           Prüfmodi und Standardwerte  ← hier Standardwerte ändern
src/user_input.py       alle Dialogfenster (Tkinter), Zahleneingabe mit Komma
src/theme.py            Farben für Fenster, Diagramme und Berichte
assets/                 Firmenlogo (logo.png, logo@2x.png) und Fenstersymbol (icon.png)
src/excel_reader.py     Einlesen der Excel-Blätter
src/cycle_detector.py   Zyklussuche, Mittelwertkurve, L1/L2, Fmax/Fmin, Prüfung
src/exporter.py         Diagramme DE/EN (matplotlib); Texte in LANGUAGES
src/report.py           PDF-Berichte DE/EN; Texte in TEXTS
```

- Einen weiteren Prüfmodus anlegen: in `src/config.py` einen Eintrag zu
  `DEFAULTS` hinzufügen; Dialog und Auswertung übernehmen ihn automatisch.
- Die Auswertung ohne Dialoge aufrufen (z. B. für Tests):
  `run_evaluation(excel_datei, export_ordner, DEFAULTS["18653"])` aus
  `main.py`.
- Die Schwelle für den Zyklusbeginn (10 N) steht als `cycle_threshold` in
  `src/config.py`.
- Bezeichner im Code sind englisch, alle Texte für Anwender deutsch.
