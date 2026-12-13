@echo off
cd /d "%~dp0"
set PY=..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe
set OUT=frostlab_results\_smoketest_v2

echo ================================================
echo  Frost Lab smoke test - bench v2.0 (not published)
echo  [1/3] Krea 2 Turbo, prompt_enhance ON, speed mode (16 images, a few minutes)
echo        - checks cache: LLM should run only on the first seed of each prompt
echo        - checks the off branch / model load-unload in *_console.txt
echo  [2/3] Krea 2 Turbo, prompt_enhance OFF, 1 image
echo  [3/3] SD1.5 512x512, 1 image
echo  Results go to %OUT%
echo ================================================
pause

echo.
echo [1/3] Krea 2 Turbo, enhance ON
%PY% frostlab_bench.py --gpu-label smoke_krea2_on --workflow krea2_turbo_t2i_api.json --mode speed --prompt-enhance on --out "%OUT%\krea2_on"
if errorlevel 1 goto fail

echo.
echo [2/3] Krea 2 Turbo, enhance OFF
%PY% frostlab_bench.py --gpu-label smoke_krea2_off --workflow krea2_turbo_t2i_api.json --mode batch --batches 1 --prompt-enhance off --out "%OUT%\krea2_off"
if errorlevel 1 goto fail

echo.
echo [3/3] SD1.5 512x512
%PY% frostlab_bench.py --gpu-label smoke_sd15_512 --workflow sd15_api.json --mode batch --batches 1 --out "%OUT%\sd15_512"
if errorlevel 1 goto fail

echo.
echo Done. Check in %OUT%:
echo   *_env.json      bench_version 2.0 / adapter / model files / prompt_enhance
echo   *_speed.csv     image_wh 1024x1024 for Krea / cached_nodes / llm_sec
echo   *_prompts\      enhanced prompt text (ON) or original prompt (OFF)
echo   *_console.txt   ComfyUI log was collected
pause
exit /b 0

:fail
echo.
echo Error. Check the message above.
pause
exit /b 1
