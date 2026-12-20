@echo off
cd /d "%~dp0"
set PY=..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe
set FP8=krea2_turbo_t2i_api.json
set OUT=frostlab_results\Report 005

echo ================================================
echo  Frost Lab Report 005 extra - Krea 2 Turbo BF16 on 16GB VRAM
echo  Run this AFTER run_report005.bat, on the same day.
echo  Step 1 makes a warmup and one test image, then waits for you.
echo  Keep Task Manager open for step 1 (memory, disk).
echo ================================================
pause

echo.
echo [1/2] BF16 test: warmup + 1 image
%PY% frostlab_bench.py --gpu-label smoke_bf16 --mode batch --batches 1 --prompt-enhance off --workflow krea2_turbo_t2i_api_bf16.json --out "frostlab_results\_smoketest_r005\bf16"
if errorlevel 1 goto fail

echo.
echo Test image finished. Close Task Manager before continuing.
choice /c YN /m "Continue with the full 15 images"
if errorlevel 2 goto stopped

echo.
echo [2/2] BF16, full 15 images
%PY% frostlab_bench.py --gpu-label krea2_bf16 --mode speed --prompt-enhance off --workflow krea2_turbo_t2i_api_bf16.json --out "%OUT%\krea2_bf16"
if errorlevel 1 goto fail

echo.
echo All done. Results: %OUT%
pause
exit /b 0

:stopped
echo.
echo Stopped after the test image. No Report 005 BF16 data was written.
pause
exit /b 0

:fail
echo.
echo Error during measurement. Check the message above.
pause
exit /b 1
