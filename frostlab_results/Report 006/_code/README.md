# Frost Lab Report 006 - code snapshot

6편 "해상도를 키우면, 뭐가 달라질까?" (Krea 2 Turbo, 0.5부터 4메가픽셀까지) 측정과 분석에 쓴 코드와 워크플로.

| 파일 | 내용 | sha256 |
| --- | --- | --- |
| frostlab_bench.py | 측정 스크립트 v2.1 (Claude 작성). v2.0에 `--megapixels`, `--multiple`, RAM 기록을 더함 | `743fa40f225dddf3073fef7ff2383737d0c67da832d6c77e518ac6f6cd352bd3` |
| frostlab_manifest.py | 생성 이미지 매니페스트 스크립트 (Claude 작성) | `81c901ec05d58f0ffa4f40c59b34f7af770036a22a4416203da3201920e19b3f` |
| krea2_turbo_t2i_api.json | Krea 2 Turbo 공식 템플릿 (Export API, LoRA 끔), FP8 Scaled. Report 004·005와 같음 | `e8e4434ae2bcff92c3b227a15e4ab16d33e5f5c54388098196ee463a1c521db0` |
| run_smoketest_r006.bat | 확인 실행, multiple 8 (결과는 `_smoketest_r006`, 측정에 쓰지 않음) | `432e2a2836f8f92380b38694650e3ca31891240a0e8e584b60beb76b798d931a` |
| run_smoketest_r006_m16.bat | 확인 실행, multiple 16 (위 파일을 16으로 부름) | `df6b7ba453930fde51a049bf5d98e00a5bea969cd49ff0392ea0df8af3cdc3df` |
| run_report006.bat | 본 측정 실행 파일 (11회) | `cc2b7d3b8245d3493074510b9a391fddae451e598dfef73fb835810c42ae610d` |
| run_report006_extra.bat | 덤 실행 파일: 0.5, 3.0, 4.0 (4.0은 시험 1장 뒤 계속할지 묻는다) | `5770fb34a4c61342b0c5553cb3cb74aba02d832275b79c4063a94a2b74e8c4b0` |
| r006_charts.py | 그래프 2종(한국어·영어)과 figures/summary.json (Claude 작성) | `74b87ffba053c75a05210799fed48d005b0260530ea9b6b5bb14eb93e70e1a2c` |
| r006_grids.py | 크기별 비교 그림과 가장자리 확대 그림 (Claude 작성) | `a948167cba19cc519321abcdd630a22a8074327ad43d368ed1214079f8f45fd6` |

측정 스크립트와 워크플로의 해시는 각 결과 폴더 env.json의 `script_sha256`, `workflow_sha256`과 같다.

## 측정 방식

- `--mode speed`, `--prompt-enhance off` (표준 프롬프트 3개 × 시드 5개 = 15장, 첫 실행 1장은 따로 기록).
- 바꾼 것은 템플릿 해상도 선택기(ResolutionSelector)의 megapixels와 multiple이다. 비율은 1:1. 실제로 쓴 값은 env.json의 `resolution_selector`에 있다.
- 한 변 = round(1024 × √megapixels ÷ multiple) × multiple. multiple 8: 1144, 1256, 1352, 1448 / multiple 16: 720, 1152, 1248, 1360, 1456, 1776, 2048. 1.0은 둘 다 1024.
- 판정은 샘플링 시간(`sampling_sec`)의 중앙값. 3% 미만 "차이 없음", 3~5% "경계", 5% 이상 "달라짐".
- 실행 순서(2026-12-26, 한 번에): 버리는 측정 → 1.0 → 1.25·1.5·1.75·2.0을 각각 multiple 8, 16 순서로 → 1.0 재측정. 10분 쉬고 버리는 측정 → 0.5 → 3.0 → 4.0 시험 1장 → 4.0.
- 1.0 재측정이 처음보다 3.7% 빨랐다("경계"). 측정 도중 속도가 3~4%씩 계단처럼 바뀐 구간이 있었고 원인은 찾지 못했다. 그래서 3~4% 정도의 차이는 해석하지 않는다.
- `ram_added_gb`(summary.json)는 장별 RAM 최대치의 중앙값에서 모델을 내린 뒤의 사용량을 뺀 값이다. PC 전체 사용량이라 다른 프로그램의 변화도 섞인다(1.75의 multiple 8은 1.5GB, 16은 3.7GB로 흔들림이 크다).

## 그림 비교

- 1.0의 처음과 재측정, Report 005 FP8 Scaled의 같은 시드 15장은 픽셀까지 같다(image_manifest.csv의 pixel_sha256).
- 가장자리 띠는 그림을 확대해 눈으로 확인했다(multiple 8과 16, 각 60장).

## 실행 환경

Comfy Desktop, ComfyUI 0.45.5, PyTorch 2.12.1+cu130, NVIDIA 드라이버 621.47, RTX 5070 Ti, RAM 32GB. Resizable BAR는 꺼져 있었다(측정을 마친 뒤에 확인, env.json에는 기록되지 않음). Report 005와 비교해 측정 스크립트만 v2.0에서 v2.1로 바뀌었다. 백그라운드 프로그램은 따로 통제하지 않았다.

실행: frostlab 폴더에서 `run_report006.bat` → `run_report006_extra.bat`.
분석: 이 폴더에서 `python r006_charts.py`, `python r006_grids.py`. 생성 이미지는 `ComfyUI-Shared/output/frostlab`에서 읽는다(다른 곳이면 환경 변수 `FROSTLAB_IMG`로 지정). 필요 패키지: pillow, matplotlib.
