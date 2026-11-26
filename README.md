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
Netzlaufwerk mit Änderungsverlauf. Zum Herunterladen brauchen Sie **kein
Konto**.

1. Öffnen Sie <https://github.com/boehmhaussermann/18653-Auswertung>.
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
  benötigten Zusatzpakete aus dem Internet. Das dauert einige Minuten.
  Danach startet es automatisch.
- Ab dem zweiten Start geht es sofort los.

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
Fenster. Im schwarzen Konsolenfenster laufen parallel Informationen mit.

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
6. Die Auswertung läuft (einige Sekunden bis wenige Minuten, je nach Anzahl
   der Proben). Danach erscheint das Fenster **„Auswertung abgeschlossen“**
   mit der Anzahl der Proben, i. O. und n. i. O. sowie den erstellten
   Dateien. **„Ordner öffnen“** zeigt den Exportordner im Explorer.
   Im Konsolenfenster steht zusätzlich die komplette Ergebnistabelle.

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
  | Ergebnis        | i. O. nur wenn beide Prüfungen i. O.                   |
  | Bemerkung       | Grund, falls eine Probe nicht auswertbar war           |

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
  L1/F1 und L2/F2 sind als Punkte markiert. Die i. O./n. i. O.-Bewertung
  steht **nicht** in den PNG-Diagrammen, sondern in der CSV-Datei und in
  den PDF-Berichten.

  Übersprungene Blätter (z. B. Infoblätter) erhalten keine Sample-Nummer.

Die verwendeten Prüfwerte und Grenzen stehen zusätzlich im Konsolenfenster.

## Häufige Probleme

| Meldung / Problem | Ursache und Lösung |
|---|---|
| „Python wurde nicht gefunden“ | Python nicht installiert oder Haken „Add python.exe to PATH“ vergessen. Python-Installer erneut starten → „Modify“ bzw. neu installieren mit Haken. |
| Fehler bei der ersten Einrichtung | Meist fehlende Internetverbindung oder Firmen-Proxy. Ordner `.venv` im Programmordner löschen, `start.bat` erneut starten. Bei Proxy-Problemen IT fragen. |
| „Kein Schnittpunkt mit … N gefunden“ | Die Mittelwertkurve erreicht die Prüfkraft F1 nicht. Prüfkraft und Messung kontrollieren. Die Probe wird als n. i. O. mit Bemerkung geführt. |
| „L2 = … liegt außerhalb des Messbereichs“ | L1 − Wegdifferenz liegt unterhalb des kleinsten gemessenen Wegs. Wegdifferenz bzw. Messung prüfen. |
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
