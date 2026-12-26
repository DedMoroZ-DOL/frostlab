@echo off
rem Report 006 smoke test. Usage:
rem   run_smoketest_r006.bat       (multiple 8, template default)
rem   run_smoketest_r006.bat 16    (multiple 16, same sizes for comparison)
cd /d "%~dp0"
set PY=..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe
set WF=krea2_turbo_t2i_api.json
set MULT=%~1
if "%MULT%"=="" set MULT=8
set OUT=frostlab_results\_smoketest_r006

echo ================================================
echo  Report 006 smoke test, bench v2.1, multiple %MULT%
echo  1 warmup + 1 image per size: 0.5 1.0 1.25 1.5 1.75 2.0 megapixels
echo  Only checks sizes, edges and logs. Not used as measurement.
echo ================================================
pause

echo.
echo [1/6] megapixels 0.5, multiple %MULT%
"%PY%" frostlab_bench.py --gpu-label smoke_m%MULT%_mp050 --mode batch --batches 1 --prompt-enhance off --workflow %WF% --megapixels 0.5 --multiple %MULT% --out "%OUT%\m%MULT%_mp050"
if errorlevel 1 goto fail

echo.
echo [2/6] megapixels 1.0, multiple %MULT%
"%PY%" frostlab_bench.py --gpu-label smoke_m%MULT%_mp100 --mode batch --batches 1 --prompt-enhance off --workflow %WF% --megapixels 1.0 --multiple %MULT% --out "%OUT%\m%MULT%_mp100"
if errorlevel 1 goto fail

echo.
echo [3/6] megapixels 1.25, multiple %MULT%
"%PY%" frostlab_bench.py --gpu-label smoke_m%MULT%_mp125 --mode batch --batches 1 --prompt-enhance off --workflow %WF% --megapixels 1.25 --multiple %MULT% --out "%OUT%\m%MULT%_mp125"
if errorlevel 1 goto fail

echo.
echo [4/6] megapixels 1.5, multiple %MULT%
"%PY%" frostlab_bench.py --gpu-label smoke_m%MULT%_mp150 --mode batch --batches 1 --prompt-enhance off --workflow %WF% --megapixels 1.5 --multiple %MULT% --out "%OUT%\m%MULT%_mp150"
if errorlevel 1 goto fail

echo.
echo [5/6] megapixels 1.75, multiple %MULT%
"%PY%" frostlab_bench.py --gpu-label smoke_m%MULT%_mp175 --mode batch --batches 1 --prompt-enhance off --workflow %WF% --megapixels 1.75 --multiple %MULT% --out "%OUT%\m%MULT%_mp175"
if errorlevel 1 goto fail

echo.
echo [6/6] megapixels 2.0, multiple %MULT%
"%PY%" frostlab_bench.py --gpu-label smoke_m%MULT%_mp200 --mode batch --batches 1 --prompt-enhance off --workflow %WF% --megapixels 2.0 --multiple %MULT% --out "%OUT%\m%MULT%_mp200"
if errorlevel 1 goto fail

echo.
echo [manifest]
"%PY%" frostlab_manifest.py "_smoketest_r006"
if errorlevel 1 goto fail

echo.
echo All done. Results: %OUT%
echo Images: ComfyUI-Shared\output\frostlab\smoke_m%MULT%_mp...
pause
exit /b 0

:fail
echo.
echo Error. Check the message above.
pause
exit /b 1
