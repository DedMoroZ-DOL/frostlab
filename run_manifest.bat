@echo off
rem Frost Lab image manifest: reads the workflow stored in each generated PNG
rem and writes frostlab_results\Report NNN\image_manifest.csv (+ image_manifest_all.csv).
rem Usage: run_manifest.bat            (all reports)
rem        run_manifest.bat "Report 006" (one report)
cd /d "%~dp0"
set PY=..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe
if "%~1"=="" (
  "%PY%" frostlab_manifest.py --all
) else (
  "%PY%" frostlab_manifest.py %*
)
pause
