# Frost Lab · The Weekly Experiment (주간 실증 프로젝트)

**한국어** | [English](README.en.md)

> 이걸 바꾸면, 뭐가 달라질까?

내 PC에서 생성형 이미지 AI(ComfyUI)를 직접 돌리고, 변수를 하나씩만 바꿔 가며 결과를 데이터로 기록하는 실증 블로그의 측정 코드와 결과 저장소입니다.

- 블로그: [Frost Lab (네이버 블로그)](https://blog.naver.com/frostlab_dedmoroz)
- 작성자: DedMoroZ
- 레딧: [u/Frostlab_DedMoroZ](https://www.reddit.com/user/Frostlab_DedMoroZ)

AI와 함께 설계하고 분석하며, 실험과 판단은 사람이 합니다. 측정 스크립트는 Claude가 작성했습니다.

## 연재

| 편 | 주제 | 결과 폴더 | 측정부 |
| --- | --- | --- | --- |
| Report 001 | [그래픽카드를 바꾸면 (RTX 3070 → RTX 5070 Ti)](https://blog.naver.com/frostlab_dedmoroz/224487051256) · [레딧 토론(영문)](https://www.reddit.com/r/comfyui/comments/1y3ji29/) | `frostlab_results/Report 001` | v1.0 (3070), v1.1 (5070 Ti) |
| Report 002 | [해상도만 키우면 (SD1.5, 512 → 1536)](https://blog.naver.com/frostlab_dedmoroz/224496721959) · [레딧 토론(영문)](https://www.reddit.com/r/comfyui/comments/1y991ua/) | `frostlab_results/Report 002` | v1.2 |
| Report 003 | [비율만 바꾸면 (SD1.5, 픽셀 수 고정)](https://blog.naver.com/frostlab_dedmoroz/224505894021) | `frostlab_results/Report 003` | v1.2 |
| Report 004 | [모델을 바꾸면 (SD1.5 → Krea 2 Turbo)](https://blog.naver.com/frostlab_dedmoroz/224514282676) · [레딧 토론(영문)](https://www.reddit.com/r/comfyui/comments/1yknm8k/) | `frostlab_results/Report 004` | v2.0 |
| Report 005 | [정밀도를 바꾸면 (Krea 2 Turbo, BF16부터 NVFP4까지)](https://blog.naver.com/frostlab_dedmoroz/224523796104) · [레딧 토론(영문)](https://www.reddit.com/r/comfyui/comments/1yq7nv0/) | `frostlab_results/Report 005` | v2.0 |
| Report 006 | [해상도를 키우면 (Krea 2 Turbo, 0.5부터 4메가픽셀까지)](https://blog.naver.com/frostlab_dedmoroz/224532495511) · [레딧 토론(영문)](https://www.reddit.com/r/comfyui/comments/1yvn0o8/) | `frostlab_results/Report 006` | v2.1 |

## 폴더 구조

| 경로 | 내용 |
| --- | --- |
| `frostlab_bench.py` | 측정 스크립트 작업본 (계속 바뀜) |
| `sd15_api.json` | SD1.5 기본 워크플로 (ComfyUI Export API) |
| `krea2_turbo_t2i_api.json` | Krea 2 Turbo 공식 템플릿 "Text to Image (Krea-2 Turbo)" (ComfyUI Export API, LoRA 끔) |
| `CHANGELOG.md` | 측정 스크립트 버전과 개정 기록 |
| `bench_versions/` | 측정 스크립트 버전별 보존 사본과 sha256 |
| `run_versions/` | 편별 실행 파일 보존 사본과 실행 방법 |
| `frostlab_results/Report NNN/` | 편별 측정 결과(CSV, env.json), 그림, 그 편에 쓴 코드 사본(`_code`) |

작업본과 보존 사본을 나눠 둡니다. 보존 사본과 지난 편의 `_code`는 고치지 않습니다.

## 측정 방법

ComfyUI API로 같은 워크플로를 같은 조건에서 반복 실행하고, 장당 시간 · 샘플링 it/s · VRAM/전력/온도 최대치를 기록합니다.

- 표준 프롬프트 세트 v1: 풍경·정물·실내 프롬프트 3개 × 시드 1001–1005
- 대표값은 중앙값. 두 조건의 차이가 3% 미만이면 "차이 없음", 3–5%는 "경계", 5% 이상이면 "달라짐"
- 결과마다 `env.json`에 GPU·드라이버·ComfyUI·PyTorch 버전과 스크립트·워크플로의 sha256이 남습니다 (v1.1부터)
- v2.0부터 워크플로마다 입력을 넣는 자리만 어댑터(`sd15`, `krea2`)로 나누고, 재는 방법은 하나로 둡니다. 버리는 첫 측정은 측정에 쓰지 않는 문장으로 돌립니다. 장마다 노드별 시간, 캐시로 건너뛴 노드, 실제 이미지 크기, ComfyUI 콘솔 로그(사용자 경로는 가림)도 남깁니다. 자세한 내용은 `CHANGELOG.md`

## 준비물

재현해 보기 전에 아래 조건을 먼저 확인해 주세요. 하나라도 빠지면 측정이 시작되지 않거나 도중에 멈춥니다.

**측정 스크립트(`frostlab_bench.py`)를 쓸 때**

| 항목 | 조건 |
| --- | --- |
| 그래픽카드 | NVIDIA 그래픽카드와 `nvidia-smi`. 시작할 때 GPU 정보를 읽기 때문에, 없으면 바로 멈춥니다 |
| ComfyUI | 실행 중이어야 합니다. Desktop·포터블·직접 설치 어느 것이든 됩니다. 기본 주소는 `127.0.0.1:8188`이고, 다르면 `--server`로 지정합니다 |
| 파이썬 | ComfyUI가 쓰는 파이썬으로 실행합니다(`aiohttp`가 들어 있음). 시스템 파이썬에는 `aiohttp`가 없어 실패할 수 있습니다 |
| 모델 | SD1.5: `v1-5-pruned-emaonly-fp16.safetensors`가 `models/checkpoints`에. Krea 2 Turbo: `krea2_turbo_fp8_scaled.safetensors`(`models/diffusion_models`), `qwen3vl_4b_fp8_scaled.safetensors`(`models/text_encoders`), `qwen_image_vae.safetensors`(`models/vae`). Krea 2 Turbo 파일은 ComfyUI 템플릿을 열면 나오는 모델 다운로드 창에서 받을 수 있습니다 |
| 운영체제 | Windows에서 측정했습니다. 다른 운영체제에서는 확인하지 않았습니다 |

**배치 파일(`run_*.bat`)을 쓸 때 추가 조건**

- Windows용 **ComfyUI Desktop**을 전제로 합니다. 배치 파일은 `..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe`를 부릅니다.
- 그래서 이 저장소 폴더가 `%LOCALAPPDATA%\Comfy-Desktop` 바로 아래, `ComfyUI-Installs` 폴더 옆에 있어야 합니다. 명령창에서 `%LOCALAPPDATA%\Comfy-Desktop`으로 이동한 뒤 `git clone https://github.com/DedMoroZ-DOL/frostlab.git`을 실행하면 이 위치에 받아집니다.
- 다른 방식으로 ComfyUI를 설치했다면 배치 파일 안의 `set PY=` 줄을 자기 ComfyUI 파이썬 경로로 바꾸거나, 아래 명령을 직접 실행하세요.
- 측정에 쓴 환경은 ComfyUI 0.45.5(Comfy Desktop)입니다. Desktop 버전에 따라 폴더 구조가 달라질 수 있습니다.

## 재현하기

1. ComfyUI를 켭니다. 워크플로는 저장소의 `sd15_api.json` 또는 `krea2_turbo_t2i_api.json`을 그대로 씁니다. 직접 만든 SD1.5 계열 워크플로를 쓰려면 KSampler가 1개인 워크플로를 Workflow → Export (API)로 저장합니다.
2. ComfyUI의 파이썬으로 측정 스크립트를 실행합니다. ComfyUI Desktop이고 이 저장소가 위 위치에 있다면 다음과 같습니다.

```
..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe frostlab_bench.py --gpu-label 5070ti --workflow sd15_api.json --out "my_results\5070ti"
```

Krea 2 Turbo는 프롬프트 늘리기(prompt_enhance)를 켤지 끌지 꼭 적어야 합니다.

```
..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe frostlab_bench.py --gpu-label krea2_on --workflow krea2_turbo_t2i_api.json --mode speed --prompt-enhance on --out "my_results\krea2_on"
```

**`--out`은 꼭 새 폴더로 지정하세요.** 저장소에 들어 있는 배치 파일과 `run_versions`의 명령은 결과를 `frostlab_results\Report NNN` 안의 원래 결과 폴더에 저장하도록 되어 있어서, 그대로 실행하면 받아 둔 원본 측정 결과를 덮어씁니다.

| 인자 | 기본값 | 설명 |
| --- | --- | --- |
| `--gpu-label` | (필수) | 결과 파일 이름에 붙는 라벨 |
| `--workflow` | (필수) | Export (API)로 저장한 워크플로 |
| `--mode` | `all` | `speed`(15장 속도 측정), `batch`(배치 한계), `all` |
| `--batches` | `1,2,4,8` | 배치 측정 크기 목록 |
| `--width`, `--height` | 워크플로 값 | 측정 해상도. sd15만 (v1.2부터, v2.0부터 기본값이 워크플로 값). krea2는 템플릿 해상도 선택기를 쓰고, 이 인자를 주면 멈춥니다 |
| `--adapter` | `auto` | `sd15`, `krea2`, `auto`(워크플로를 보고 고름) (v2.0부터) |
| `--prompt-enhance` | (krea2 필수) | `on` 또는 `off` (v2.0부터) |
| `--out` | `frostlab_results` | 결과 저장 폴더 |

결과 수치는 그래픽카드, 드라이버, ComfyUI·PyTorch 버전에 따라 달라집니다. 비교할 때는 결과 폴더의 `env.json`에 남은 환경을 함께 확인하세요.

편마다 실제로 쓴 명령은 `run_versions/README.md`에 있습니다.

## 라이선스

코드는 [MIT License](LICENSE)를 따릅니다.
