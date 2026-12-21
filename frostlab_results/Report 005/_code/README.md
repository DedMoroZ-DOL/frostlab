# Frost Lab Report 005 - code snapshot

5편 "정밀도를 바꾸면, 뭐가 달라질까?" (Krea 2 Turbo, BF16부터 NVFP4까지) 측정과 분석에 쓴 코드와 워크플로.

| 파일 | 내용 | sha256 |
| --- | --- | --- |
| frostlab_bench.py | 측정 스크립트 v2.0 (Claude 작성, Report 004와 같음) | `6c9ef6a2f5d5b7078ffa5893c8ddfba420b34f7eff4a89d43ff18aa6842d743e` |
| krea2_turbo_t2i_api.json | Krea 2 Turbo 공식 템플릿 "Text to Image (Krea-2 Turbo)" (Export API, LoRA 끔), FP8 Scaled. Report 004와 같음 | `e8e4434ae2bcff92c3b227a15e4ab16d33e5f5c54388098196ee463a1c521db0` |
| krea2_turbo_t2i_api_int8_convrot.json | 위와 같고 모델 파일 이름만 `krea2_turbo_int8_convrot.safetensors` | `8e9df8630b8a52be0e485037449cd6d66c0cd86384ed003a07afe59b6cd24634` |
| krea2_turbo_t2i_api_mxfp8.json | 위와 같고 모델 파일 이름만 `krea2_turbo_mxfp8.safetensors` | `3a4cd18d77fdef98b8aaa5a7a70440f14c30b8bf8a9108cdfb0cbf2a1e1e48c2` |
| krea2_turbo_t2i_api_nvfp4.json | 위와 같고 모델 파일 이름만 `krea2_turbo_nvfp4.safetensors` | `675e8f2a300b507176095ef79c7e083d8fd6a248ac928ed4cb7588580e0731f1` |
| krea2_turbo_t2i_api_bf16.json | 위와 같고 모델 파일 이름만 `krea2_turbo_bf16.safetensors` | `bddafd66d9aa6e90c77220cfa79e3fd6a5bf5b2444371a186d552e5368b0ebe9` |
| run_smoketest_r005.bat | 확인 실행 (형식마다 예열 1장 + 1장, 결과는 `frostlab_results/_smoketest_r005`, 측정에 쓰지 않음) | `7dff66d49ab1dccfcf30190d6b35e4f55e2c355ea888cef5186afab80ec6c376` |
| run_report005.bat | Report 005 본 측정 실행 파일 | `b0a796f9d1d8a0b85c82145e4b3169b52debb81cbaa758b62834315c8c6b2f6c` |
| run_report005_bf16.bat | 덤: BF16 실행 파일 (시험 1장 뒤 계속할지 묻는다) | `99f9c6b8d0aaebaa8c2cfd153ec166859a3bb657d6ee1ede97da4ddda5965567` |
| r005_charts.py | 그래프 4종(한국어·영어)과 figures/summary.json (Claude 작성) | `21cd871975cc515b6e9815f8c867f1f908c5bfd78a67a2db3bb14c4470eb1400` |
| r005_grids.py | 프롬프트별 비교 그림 (형식 5 × 시드 5, Claude 작성) | `9ab7909d955a7d4bbe39fe00fa253a4b4c25a1cac261ea1fddf572bbcc49a761` |
| r005_pixel_compare.py | 같은 그림 확인과 BF16과의 픽셀 차이 계산 (Claude 작성) | `b2f2b3386e2155a4af27ffb47c19dab6b18aba8262d64f4d479a08b91f0718ec` |

측정 스크립트와 워크플로의 해시는 각 결과 폴더 env.json의 `script_sha256`, `workflow_sha256`과 같다.

## 측정 방식

- 측정 스크립트 v2.0, `--mode speed`, `--prompt-enhance off` (표준 프롬프트 3개 × 시드 5개 = 15장, 첫 실행 1장은 따로 기록).
- 바꾼 것은 그림 그리는 모델 파일 하나다. 텍스트 인코더(qwen3vl_4b_fp8_scaled)와 VAE(qwen_image_vae)는 Report 004와 같다.
- prompt_enhance는 템플릿 기본값(켬)이 아니라 끔으로 쟀다. 문장을 늘리는 시간과 늘어난 문장이 정밀도의 영향과 섞이지 않게 하려고.
- 판정은 샘플링 시간(`sampling_sec`)의 중앙값으로 측정 전에 정했다. 한 장 전체 시간에는 이미지 저장 시간(장마다 0.1~0.5초)의 흔들림이 섞이기 때문이다. 판정 기준은 3% 미만 "차이 없음", 3~5% "경계", 5% 이상 "달라짐".
- 실행 순서(같은 날 한 번에): 버리는 측정(FP8 Scaled, `frostlab_results/_dryrun/report005_discard`, 결과에 쓰지 않음) → FP8 Scaled(기준) → INT8 ConvRot → MXFP8 → NVFP4 → FP8 Scaled 재측정(`krea2_fp8s_end`, 흐름 확인, −0.06%). 그 뒤 10분 쉬고 `run_report005_bf16.bat`로 BF16을 따로 쟀다.
- MXFP8은 15장 중 4장이 9.6~10.2초로 튀어 흔들림이 5%를 넘었다. 원칙대로 이 사실을 밝히고 "차이 없음"(+0.8%)으로 보수적으로 판정했다.
- BF16 모델 파일(약 24.4GB)은 VRAM 16GB를 넘는다. 최대 VRAM은 다른 형식과 같은 15.4GB였고 15장 모두 정상으로 끝났다. RAM 사용량은 기록하지 않았다.

## 그림 비교

- `r005_pixel_compare.py`는 PNG를 열어 RGB 값을 비교한다. PNG 안의 저장 정보 때문에 파일 크기는 몇 바이트씩 다르므로 파일이 아니라 픽셀을 비교한다.
- FP8 Scaled 기준(2번)과 재측정(6번)의 같은 시드 15쌍은 모든 픽셀 값이 같았다. 확인 실행 그림(형식마다 풍경 시드 1001 한 장)도 본 측정의 같은 그림과 같았다.
- BF16과의 차이는 같은 시드끼리 |픽셀 − BF16|의 평균(0~255)이다. "얼마나 다른가"이지 "얼마나 잘 그렸나"가 아니다.

## 다른 카드 값의 출처

`r005_gpus` 그래프의 RTX 4060 Ti 16GB 값은 Krea 2 Turbo Formats Benchmark Contributors(Merserk)의 "Krea 2 Turbo ComfyUI Format Fidelity Benchmark"에서 가져왔다. CC BY 4.0(https://creativecommons.org/licenses/by/4.0/)으로 공개된 자료다.
https://huggingface.co/datasets/Merserk/Krea-2-Turbo-Checkpoint-Format-Benchmark
공개된 샘플링 시간(초)을 그쪽 FP8 Scaled 시간으로 나눠 비율로 바꿨다(`r005_charts.py`에 원래 숫자가 있다). 측정 방법과 환경이 다르므로 형식끼리의 순서만 비교한다.

## 실행 환경

Comfy Desktop, ComfyUI 0.45.5, PyTorch 2.12.1+cu130, NVIDIA 드라이버 621.47, RTX 5070 Ti. 2026-12-19 측정. 확인 실행은 2026-12-16.
Report 004와 비교해 ComfyUI·PyTorch·드라이버·측정 스크립트는 그대로다. 새로 받은 모델 파일 네 개의 SHA256은 공개된 값과 같았다(블로그 글의 출처에 적음).
측정할 때 켜 둔 프로그램은 ComfyUI, Claude 앱, 탐색기다. 백그라운드 프로그램은 따로 통제하지 않았다.
실제로 잰 환경은 각 결과 폴더의 env.json에 있다.

실행: frostlab 폴더에서 `run_smoketest_r005.bat` → `run_report005.bat` → `run_report005_bf16.bat`. 워크플로 JSON 다섯 개를 frostlab 폴더에 함께 둔다.
분석: 이 폴더에서 `python r005_pixel_compare.py`, `python r005_charts.py`, `python r005_grids.py`. 생성 이미지는 `ComfyUI-Shared/output/frostlab`에서 읽는다(다른 곳이면 환경 변수 `FROSTLAB_IMG`로 지정). 필요 패키지: numpy, pillow, matplotlib, opencv-python(r005_charts.py만).
