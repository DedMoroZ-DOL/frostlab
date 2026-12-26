@echo off
cd /d "%~dp0"
set PY=..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe
set WF=krea2_turbo_t2i_api.json
set MULT=16
set OUT=frostlab_results\Report 006
set DRY=frostlab_results\_dryrun\report006_discard

echo ================================================
echo  Frost Lab Report 006 extra - outside the 1.0 to 2.0 range
echo  Run this AFTER run_report006.bat, same day, after a 10 minute rest.
echo  0.5 and 3.0 run first. Then one 4.0 test image, and it waits for you.
echo  4.0 may not fit in 16GB VRAM.
echo ================================================
pause

echo.
echo [0/4] Discard run, 1.0 megapixels (not used in the report)
"%PY%" frostlab_bench.py --gpu-label discard --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.0 --multiple %MULT% --out "%DRY%"
if errorlevel 1 goto fail

echo.
echo [1/4] 0.5 megapixels, 720x720
"%PY%" frostlab_bench.py --gpu-label krea2_m16_mp050 --mode speed --prompt-enhance off --workflow %WF% --megapixels 0.5 --multiple %MULT% --out "%OUT%\krea2_m16_mp050"
if errorlevel 1 goto fail

echo.
echo [2/4] 3.0 megapixels, 1776x1776
"%PY%" frostlab_bench.py --gpu-label krea2_m16_mp300 --mode speed --prompt-enhance off --workflow %WF% --megapixels 3.0 --multiple %MULT% --out "%OUT%\krea2_m16_mp300"
if errorlevel 1 goto fail

echo.
echo [3/4] 4.0 megapixels test: warmup + 1 image
"%PY%" frostlab_bench.py --gpu-label smoke_m16_mp400 --mode batch --batches 1 --prompt-enhance off --workflow %WF% --megapixels 4.0 --multiple %MULT% --out "frostlab_results\_smoketest_r006\m16_mp400"
if errorlevel 1 goto fail

echo.
echo Test image finished. Check the line above: ok or oom, and the seconds.
choice /c YN /m "Continue with the full 15 images at 4.0"
if errorlevel 2 goto manifest

echo.
echo [4/4] 4.0 megapixels, 2048x2048, full 15 images
"%PY%" frostlab_bench.py --gpu-label krea2_m16_mp400 --mode speed --prompt-enhance off --workflow %WF% --megapixels 4.0 --multiple %MULT% --out "%OUT%\krea2_m16_mp400"
if errorlevel 1 goto fail

:manifest
echo.
echo [manifest]
"%PY%" frostlab_manifest.py "Report 006"
if errorlevel 1 goto fail

echo.
echo All done. Results: %OUT%
pause
exit /b 0

:fail
echo.
echo Error during measurement. Check the message above.
pause
exit /b 1
