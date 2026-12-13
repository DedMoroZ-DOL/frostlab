# Frost Lab Report 004 - code snapshot

4편 "모델을 바꾸면, 뭐가 달라질까?" (SD1.5 → Krea 2 Turbo, 각 모델의 기본값) 측정에 쓴 코드와 워크플로.

| 파일 | 내용 | sha256 |
| --- | --- | --- |
| frostlab_bench.py | 측정 스크립트 v2.0 (Claude 작성) | `6c9ef6a2f5d5b7078ffa5893c8ddfba420b34f7eff4a89d43ff18aa6842d743e` |
| sd15_api.json | SD1.5 기본 7노드 워크플로 (Export API, 512×512) | `60ab6ad6318dd34ee70eaf6cd64f40f1ecfd5327c1f99718adfd8417f2f9f255` |
| krea2_turbo_t2i_api.json | Krea 2 Turbo 공식 템플릿 "Text to Image (Krea-2 Turbo)" (Export API, LoRA 끔) | `e8e4434ae2bcff92c3b227a15e4ab16d33e5f5c54388098196ee463a1c521db0` |
| run_report004.bat | Report 004 측정 실행 파일 | `afdec86c87acb1e553e4cfa7c7a1f662561eb2fd28a43929d24016b3718948b8` |

위 해시는 각 결과 폴더 env.json의 `script_sha256`, `workflow_sha256`과 같다.

## 측정 방식

- 측정 스크립트 v2.0, `--mode speed`만 쓴다 (표준 프롬프트 3개 × 시드 5개 = 15장, 첫 실행 1장은 따로 기록).
- v2.0부터 버리는 첫 실행은 측정에 쓰지 않는 문장(`WARMUP_PROMPT`)으로 돌린다. v1.x처럼 PROMPTS[0]로 돌리면 p0의 텍스트 인코딩만 캐시에 남는다. 자세한 내용은 저장소의 CHANGELOG.md.
- 어댑터: sd15는 v1.2와 같은 자리에 같은 값을 넣는다. krea2는 템플릿 연결을 그대로 두고 사용자 프롬프트, prompt_enhance 스위치, KSampler 시드만 바꾼다. 해상도는 템플릿의 해상도 선택기(1:1, 1메가픽셀 → 1024×1024)를 그대로 쓴다.
- 실행 순서(같은 날 한 번에): 버리는 측정(SD1.5 512, `frostlab_results/_dryrun/report004_discard`, 결과에 쓰지 않음) → SD1.5 512(기준) → SD1.5 1024 → Krea 2 Turbo prompt_enhance 켬 → 끔 → SD1.5 512 재측정(`sd15_512_end`, 하루 사이 흐름 확인, +0.70%).
- prompt_enhance의 텍스트 생성 시드는 템플릿 기본값(0) 그대로다. 같은 프롬프트면 늘어난 문장이 같아서, 시드만 바뀌는 장에서는 ComfyUI가 텍스트 생성 결과를 캐시에서 다시 쓴다. 15장 중 프롬프트별 첫 장 3장만 LLM이 돈다.
- 켬을 먼저, 끔을 나중에 쟀고 순서를 바꿔 다시 재지는 않았다.

## 실행 환경

Comfy Desktop, ComfyUI 0.45.5, PyTorch 2.12.1+cu130, NVIDIA 드라이버 621.47, RTX 5070 Ti. 2026-12-11 측정.
Report 003(드라이버 621.40) 뒤 HDMI 보조 모니터의 화면 깜빡임 때문에 DDU로 드라이버를 지우고 621.47을 새로 설치했다. ComfyUI·PyTorch는 그대로다.
측정할 때 켜 둔 프로그램은 ComfyUI와 Claude 앱뿐이다. 백그라운드 프로그램은 따로 통제하지 않았다.
실제로 잰 환경은 각 결과 폴더의 env.json에 있다.
실행: frostlab 폴더에서 `run_report004.bat` 실행.
