@echo off
cd /d "%~dp0"
set PY=..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe
set SD=sd15_api.json
set KR=krea2_turbo_t2i_api.json
set R4=frostlab_results\Report 004
set DRY=frostlab_results\_dryrun\report004_discard

echo ================================================
echo  Frost Lab Report 004 - SD1.5 vs Krea 2 Turbo, RTX 5070 Ti
echo  bench v2.0 / speed mode only / 6 runs (first one is discarded)
echo  Each model uses its own defaults:
echo    SD1.5  : old 7-node workflow, 512x512 (+1024x1024 for same-size check)
echo    Krea 2 : ComfyUI official template, resolution selector, LoRA off
echo ------------------------------------------------
echo  Check first: ComfyUI running / only Claude app open / 2 monitors
echo               Ryzen Master Default / NVIDIA app auto-tune OFF
echo               Write down any ComfyUI or driver update since Report 003
echo  Reproducing? Change R4 above to a NEW folder,
echo               otherwise the original results are overwritten.
echo ================================================
pause

echo.
echo [0/5] Discard run (SD1.5 512, not used in the report)
%PY% frostlab_bench.py --gpu-label discard --mode speed --workflow %SD% --out "%DRY%"
if errorlevel 1 goto fail

echo.
echo [1/5] SD1.5 512x512 (baseline)
%PY% frostlab_bench.py --gpu-label sd15_512 --mode speed --workflow %SD% --out "%R4%\sd15_512"
if errorlevel 1 goto fail

echo.
echo [2/5] SD1.5 1024x1024 (same size as Krea 2)
%PY% frostlab_bench.py --gpu-label sd15_1024 --mode speed --width 1024 --height 1024 --workflow %SD% --out "%R4%\sd15_1024"
if errorlevel 1 goto fail

echo.
echo [3/5] Krea 2 Turbo, prompt_enhance ON (template default)
%PY% frostlab_bench.py --gpu-label krea2_enhance_on --mode speed --prompt-enhance on --workflow %KR% --out "%R4%\krea2_enhance_on"
if errorlevel 1 goto fail

echo.
echo [4/5] Krea 2 Turbo, prompt_enhance OFF
%PY% frostlab_bench.py --gpu-label krea2_enhance_off --mode speed --prompt-enhance off --workflow %KR% --out "%R4%\krea2_enhance_off"
if errorlevel 1 goto fail

echo.
echo [5/5] SD1.5 512x512 again (end-of-day drift check)
%PY% frostlab_bench.py --gpu-label sd15_512_end --mode speed --workflow %SD% --out "%R4%\sd15_512_end"
if errorlevel 1 goto fail

echo.
echo All done. Results: %R4%
pause
exit /b 0

:fail
echo.
echo Error during measurement. Check the message above.
pause
exit /b 1
