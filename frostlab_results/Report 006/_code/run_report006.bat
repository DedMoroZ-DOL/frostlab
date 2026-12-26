@echo off
cd /d "%~dp0"
set PY=..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe
set WF=krea2_turbo_t2i_api.json
set OUT=frostlab_results\Report 006
set DRY=frostlab_results\_dryrun\report006_discard

echo ================================================
echo  Frost Lab Report 006 - Krea 2 Turbo resolution, RTX 5070 Ti
echo  bench v2.1 / speed mode only / 11 runs (first one is discarded)
echo  1:1, FP8 Scaled, prompt_enhance OFF, LoRA off
echo  Each size runs twice in a row: multiple 8 (template default), then 16
echo  1.0 is 1024x1024 either way, so it is measured once (and again at the end)
echo ------------------------------------------------
echo  Check first: ComfyUI started 10 minutes ago / only Claude app open
echo               2 monitors / Ryzen Master Default / NVIDIA app auto-tune OFF
echo  Reproducing? Change OUT above to a NEW folder,
echo               otherwise the original results are overwritten.
echo ================================================
pause

echo.
echo [0/10] Discard run, 1.0 megapixels (not used in the report)
"%PY%" frostlab_bench.py --gpu-label discard --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.0 --multiple 8 --out "%DRY%"
if errorlevel 1 goto fail

echo.
echo [1/10] 1.0 megapixels, 1024x1024 (baseline)
"%PY%" frostlab_bench.py --gpu-label krea2_mp100 --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.0 --multiple 8 --out "%OUT%\krea2_mp100"
if errorlevel 1 goto fail

echo.
echo [2/10] 1.25 megapixels, multiple 8, 1144x1144
"%PY%" frostlab_bench.py --gpu-label krea2_m8_mp125 --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.25 --multiple 8 --out "%OUT%\krea2_m8_mp125"
if errorlevel 1 goto fail

echo.
echo [3/10] 1.25 megapixels, multiple 16, 1152x1152
"%PY%" frostlab_bench.py --gpu-label krea2_m16_mp125 --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.25 --multiple 16 --out "%OUT%\krea2_m16_mp125"
if errorlevel 1 goto fail

echo.
echo [4/10] 1.5 megapixels, multiple 8, 1256x1256
"%PY%" frostlab_bench.py --gpu-label krea2_m8_mp150 --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.5 --multiple 8 --out "%OUT%\krea2_m8_mp150"
if errorlevel 1 goto fail

echo.
echo [5/10] 1.5 megapixels, multiple 16, 1248x1248
"%PY%" frostlab_bench.py --gpu-label krea2_m16_mp150 --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.5 --multiple 16 --out "%OUT%\krea2_m16_mp150"
if errorlevel 1 goto fail

echo.
echo [6/10] 1.75 megapixels, multiple 8, 1352x1352
"%PY%" frostlab_bench.py --gpu-label krea2_m8_mp175 --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.75 --multiple 8 --out "%OUT%\krea2_m8_mp175"
if errorlevel 1 goto fail

echo.
echo [7/10] 1.75 megapixels, multiple 16, 1360x1360
"%PY%" frostlab_bench.py --gpu-label krea2_m16_mp175 --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.75 --multiple 16 --out "%OUT%\krea2_m16_mp175"
if errorlevel 1 goto fail

echo.
echo [8/10] 2.0 megapixels, multiple 8, 1448x1448
"%PY%" frostlab_bench.py --gpu-label krea2_m8_mp200 --mode speed --prompt-enhance off --workflow %WF% --megapixels 2.0 --multiple 8 --out "%OUT%\krea2_m8_mp200"
if errorlevel 1 goto fail

echo.
echo [9/10] 2.0 megapixels, multiple 16, 1456x1456
"%PY%" frostlab_bench.py --gpu-label krea2_m16_mp200 --mode speed --prompt-enhance off --workflow %WF% --megapixels 2.0 --multiple 16 --out "%OUT%\krea2_m16_mp200"
if errorlevel 1 goto fail

echo.
echo [10/10] 1.0 megapixels again (drift and same-image check)
"%PY%" frostlab_bench.py --gpu-label krea2_mp100_end --mode speed --prompt-enhance off --workflow %WF% --megapixels 1.0 --multiple 8 --out "%OUT%\krea2_mp100_end"
if errorlevel 1 goto fail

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
