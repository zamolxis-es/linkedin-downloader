@echo off
cd /d "%~dp0"
echo Actualizez yt-dlp...
".venv\Scripts\python.exe" -m pip install --upgrade yt-dlp
echo.
echo Gata. Ruleaza asta cand descarcarile incep sa dea eroare
echo - de obicei inseamna ca LinkedIn si-a schimbat ceva.
pause
