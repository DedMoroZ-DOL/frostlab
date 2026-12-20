@echo off
cd /d "%~dp0"
set PY=..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe
set FP8=krea2_turbo_t2i_api.json
set OUT=frostlab_results\_smoketest_r005

echo ================================================
echo  Report 005 smoke test: 1 warmup + 1 image per format
echo  Only checks that each format runs. Not used in the report.
echo ================================================
pause

echo.
echo [1/4] FP8 Scaled
%PY% frostlab_bench.py --gpu-label smoke_fp8s --mode batch --batches 1 --prompt-enhance off --workflow %FP8% --out "%OUT%\fp8s"
if errorlevel 1 goto fail

echo.
echo [2/4] INT8 ConvRot
%PY% frostlab_bench.py --gpu-label smoke_int8 --mode batch --batches 1 --prompt-enhance off --workflow krea2_turbo_t2i_api_int8_convrot.json --out "%OUT%\int8"
if errorlevel 1 goto fail

echo.
echo [3/4] MXFP8
%PY% frostlab_bench.py --gpu-label smoke_mxfp8 --mode batch --batches 1 --prompt-enhance off --workflow krea2_turbo_t2i_api_mxfp8.json --out "%OUT%\mxfp8"
if errorlevel 1 goto fail

echo.
echo [4/4] NVFP4
%PY% frostlab_bench.py --gpu-label smoke_nvfp4 --mode batch --batches 1 --prompt-enhance off --workflow krea2_turbo_t2i_api_nvfp4.json --out "%OUT%\nvfp4"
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
