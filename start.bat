@echo off
rem ------------------------------------------------------------
rem  Startet die Auswertung 18651 / 18653 per Doppelklick.
rem  Beim ersten Start werden die benoetigten Pakete installiert
rem  (dauert einige Minuten, Internet noetig).
rem  Danach laeuft das Programm ohne Konsolenfenster.
rem ------------------------------------------------------------
chcp 65001 >nul
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo.
    echo FEHLER: Python wurde nicht gefunden.
    echo Bitte Python installieren, siehe README.md, Abschnitt "Installation".
    echo.
    pause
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
