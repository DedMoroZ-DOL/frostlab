@echo off
cd /d "%~dp0"
set PY=..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe
set FP8=krea2_turbo_t2i_api.json
set OUT=frostlab_results\Report 005
set DRY=frostlab_results\_dryrun\report005_discard

echo ================================================
echo  Frost Lab Report 005 - Krea 2 Turbo precision, RTX 5070 Ti
echo  bench v2.0 / speed mode only / 6 runs (first one is discarded)
echo  Only the diffusion model file changes. prompt_enhance OFF, LoRA off
echo ------------------------------------------------
echo  Check first: run_smoketest_r005.bat passed / ComfyUI running
echo               only Claude app open / 2 monitors
echo               Ryzen Master Default / NVIDIA app auto-tune OFF
echo  Reproducing? Change OUT above to a NEW folder,
echo               otherwise the original results are overwritten.
echo ================================================
pause

echo.
echo [0/5] Discard run (FP8 Scaled, not used in the report)
%PY% frostlab_bench.py --gpu-label discard --mode speed --prompt-enhance off --workflow %FP8% --out "%DRY%"
if errorlevel 1 goto fail

echo.
echo [1/5] FP8 Scaled (baseline)
%PY% frostlab_bench.py --gpu-label krea2_fp8s --mode speed --prompt-enhance off --workflow %FP8% --out "%OUT%\krea2_fp8s"
if errorlevel 1 goto fail

echo.
echo [2/5] INT8 ConvRot
%PY% frostlab_bench.py --gpu-label krea2_int8 --mode speed --prompt-enhance off --workflow krea2_turbo_t2i_api_int8_convrot.json --out "%OUT%\krea2_int8"
if errorlevel 1 goto fail

echo.
echo [3/5] MXFP8
%PY% frostlab_bench.py --gpu-label krea2_mxfp8 --mode speed --prompt-enhance off --workflow krea2_turbo_t2i_api_mxfp8.json --out "%OUT%\krea2_mxfp8"
if errorlevel 1 goto fail

echo.
echo [4/5] NVFP4
%PY% frostlab_bench.py --gpu-label krea2_nvfp4 --mode speed --prompt-enhance off --workflow krea2_turbo_t2i_api_nvfp4.json --out "%OUT%\krea2_nvfp4"
if errorlevel 1 goto fail

echo.
echo [5/5] FP8 Scaled again (drift and same-image check)
%PY% frostlab_bench.py --gpu-label krea2_fp8s_end --mode speed --prompt-enhance off --workflow %FP8% --out "%OUT%\krea2_fp8s_end"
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
