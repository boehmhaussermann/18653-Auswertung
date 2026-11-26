@echo off
rem ------------------------------------------------------------
rem  Startet die Auswertung 18651 / 18653 per Doppelklick.
rem  Beim ersten Start werden die benoetigten Pakete installiert
rem  (dauert einige Minuten, Internet noetig).
rem  Danach laeuft das Programm ohne Konsolenfenster.
rem ------------------------------------------------------------
chcp 65001 >nul
cd /d "%~dp0"

rem Python suchen. Es muss wirklich laufen und mindestens Version 3.10
rem sein ("python" kann unter Windows nur ein Verweis auf den
rem Microsoft Store sein, obwohl Python gar nicht installiert ist).
set "CHECK=import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
set "PY="
py -3 -c "%CHECK%" >nul 2>nul && set "PY=py -3"
if not defined PY (
    python -c "%CHECK%" >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo.
    echo ============================================================
    echo  Python ^(Version 3.10 oder neuer^) wurde nicht gefunden.
    echo ============================================================
    echo.
    echo  Das Programm braucht Python. So geht es weiter:
    echo.
    echo   1. Die Python-Downloadseite wird gleich im Browser geoeffnet.
    echo   2. "Download Python" anklicken und die Datei starten.
    echo   3. WICHTIG: Haken bei "Add python.exe to PATH" setzen,
    echo      dann "Install Now".
    echo   4. Danach start.bat erneut doppelklicken.
    echo.
    echo  Ohne Installationsrechte bitte an die IT wenden.
    echo.
    pause
    start "" "https://www.python.org/downloads/"
    exit /b 1
)

if not exist ".venv\installiert.txt" (
    echo Erster Start: Programmumgebung wird eingerichtet. Bitte warten ...
    %PY% -m venv .venv
    if errorlevel 1 goto fehler
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto fehler
    echo ok> ".venv\installiert.txt"
    echo Einrichtung abgeschlossen.
    echo.
)

rem "start.bat konsole" zeigt alle Ausgaben im Konsolenfenster (Fehlersuche)
if /i "%~1"=="konsole" (
    ".venv\Scripts\python.exe" main.py
    echo.
    pause
    exit /b 0
)

rem Normaler Start: ohne Konsolenfenster, dieses Fenster schliesst sich
start "" ".venv\Scripts\pythonw.exe" main.py
exit /b 0

:fehler
echo.
echo FEHLER bei der Einrichtung. Bitte Internetverbindung pruefen und
echo den Ordner ".venv" loeschen, dann start.bat erneut starten.
echo.
pause
exit /b 1
