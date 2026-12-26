r"""
Frost Lab 측정 스크립트 — "이걸 바꾸면, 뭐가 달라질까?"

ComfyUI API로 같은 워크플로를 같은 조건에서 반복 실행하고,
장당 시간 · 샘플링 it/s · VRAM/전력/온도 최대치 · 노드별 구간 시간 · 캐시 여부를 CSV로 남긴다.
추가 설치 필요 없음 (ComfyUI에 들어 있는 aiohttp만 사용).

구조 (v2.0)
  재는 방법(시간 · 버리는 첫 측정 · 중앙값 · 전력/VRAM · env.json · CSV)은 하나다.
  모델마다 다른 것은 "입력을 어느 노드에 넣는가"뿐이고, 이것만 어댑터로 나눈다.
    sd15  : 예전 기본 7노드 워크플로 (CheckpointLoaderSimple + KSampler 1개)
    krea2 : ComfyUI 공식 템플릿 "Text to Image (Krea-2 Turbo)"를 Export (API)한 것
  --adapter auto 이면 워크플로 안의 노드를 보고 고른다.

준비
  1) ComfyUI를 새로 켠다 (게임, 브라우저 영상 등 GPU 쓰는 건 꺼 둔다)
  2) 워크플로를 열고 Workflow 메뉴 → Export (API) 로 이 폴더에 저장
     (일반 Save 파일은 안 됨)

실행 (Comfy Desktop 기준, 이 폴더에서 명령창 열고)
  ..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe frostlab_bench.py ^
      --gpu-label sd15_512 --workflow sd15_api.json --mode speed
  ..\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe frostlab_bench.py ^
      --gpu-label krea2_enhance_on --workflow krea2_turbo_t2i_api.json --mode speed --prompt-enhance on

  해상도
    sd15  : 워크플로에 저장된 값(512×512)이 기본. --width/--height로 바꿀 수 있다.
    krea2 : 템플릿의 해상도 선택기(1:1, 1메가픽셀, 8의 배수) 그대로. --width/--height를 주면 멈춘다.
            --megapixels, --multiple로 선택기의 값만 바꿀 수 있다 (v2.1, 비율은 그대로).
            실제로 저장된 이미지 크기는 장마다 CSV에 기록한다.
  prompt_enhance (krea2만, 필수) : --prompt-enhance on 또는 off. 템플릿 기본값은 on.

측정부 버전 (자세한 내용은 CHANGELOG.md)
  측정 방식이 바뀌지 않는 수정은 x.y, 측정 방식이 바뀌면 큰 번호를 올린다.
  큰 번호가 바뀌면 글에 고지하고 기준선부터 다시 잰다.

결과 (--out 폴더)
  <라벨>_speed.csv     속도 측정 (프롬프트 3개 × 시드 5개)
  <라벨>_batch.csv     배치 한계 측정
  <라벨>_env.json      GPU·드라이버·PyTorch·ComfyUI 버전, 모델 파일, 첫 실행 시간
  <라벨>_console.txt   측정 동안의 ComfyUI 콘솔 로그 (모델 오르내림 확인용)
  <라벨>_prompts/      krea2: 미리보기 노드가 보여 준, 실제로 들어간 프롬프트 전문 (장마다)
  이미지는 ComfyUI output/frostlab/<라벨>/ 에 저장
"""

import argparse
import asyncio
import copy
import csv
import hashlib
import json
import os
import re
import statistics
import struct
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from urllib.parse import urlencode

try:
    import aiohttp
except ImportError:
    sys.exit("aiohttp가 없습니다. ComfyUI의 .venv 파이썬으로 실행해 주세요.")
try:
    import psutil  # ComfyUI에 들어 있다. 없으면 RAM 칸만 비운다.
except ImportError:
    psutil = None

BENCH_VERSION = "2.1"

# ── 고정 조건 (표준 프롬프트 세트 v1) ──────────────────────
# 사람이 나오지 않는, 성격이 다른 세 장면. 세트를 바꾸면 v2로 따로 선언한다.
PROMPTS = [
    "misty mountain lake at dawn, pine forest, soft light, highly detailed landscape",
    "still life of ceramic teapot and lemons on a wooden table, window light, oil painting",
    "empty library interior with tall bookshelves and a spiral staircase, warm lamps",
]
# '5회 반복' 대신 고정된 시드 5개. 같은 입력을 다시 넣으면 ComfyUI가 캐시 결과를
# 돌려줘서 실제 생성이 안 일어나기 때문.
SEEDS = [1001, 1002, 1003, 1004, 1005]

# 버리는 첫 측정 (v2.0부터 측정 프롬프트와 다른 문장을 쓴다)
# v1.x는 PROMPTS[0]로 첫 측정을 해서 p0의 텍스트 인코딩만 캐시에 남았다.
# 그 결과 p0의 첫 장만 인코딩 없이, p1·p2의 첫 장은 인코딩을 포함해 재졌다.
# 측정에 쓰지 않는 문장으로 바꿔 세 프롬프트가 같은 조건에서 시작하게 한다.
WARMUP_PROMPT = "plain grey concrete wall, flat daylight, simple texture"
WARMUP_SEED = 999
# ─────────────────────────────────────────────────────────


def smi(fields, gpu_index):
    out = subprocess.run(
        ["nvidia-smi", f"-i={gpu_index}", f"--query-gpu={fields}",
         "--format=csv,noheader,nounits"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return [x.strip() for x in out.split(",")]


def ram_used_mb():
    """PC 전체의 RAM 사용량(MB). ComfyUI만의 몫이 아니라 바탕화면 등 다른 프로그램도 들어 있다."""
    if psutil is None:
        return None
    m = psutil.virtual_memory()
    return round((m.total - m.available) / 1024 ** 2)


def sha256_of(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def to_float(x):
    try:
        return float(x)
    except ValueError:
        return None


def is_link(v):
    """API 워크플로에서 다른 노드 출력과 연결된 입력은 ["노드ID", 출력번호] 모양이다."""
    return isinstance(v, list) and len(v) == 2 and isinstance(v[0], str)


def png_size(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", data[16:24])
    return w, h


class GpuMonitor(threading.Thread):
    """생성 중 0.1초마다 nvidia-smi와 RAM 사용량을 읽어 최대치를 기록."""

    def __init__(self, gpu_index):
        super().__init__(daemon=True)
        self.gpu_index = gpu_index
        self.stop_evt = threading.Event()
        self.peak = {"vram": None, "power": None, "temp": None, "ram": None}

    def run(self):
        while not self.stop_evt.is_set():
            try:
                vals = smi("memory.used,power.draw,temperature.gpu", self.gpu_index)
                for key, v in zip(("vram", "power", "temp"), vals):
                    v = to_float(v)
                    if v is not None and (self.peak[key] is None or v > self.peak[key]):
                        self.peak[key] = v
            except Exception:
                pass
            try:
                ram = ram_used_mb()
                if ram is not None and (self.peak["ram"] is None or ram > self.peak["ram"]):
                    self.peak["ram"] = ram
            except Exception:
                pass
            time.sleep(0.1)

    def stop(self):
        self.stop_evt.set()
        self.join(timeout=3)


# ── 어댑터: 워크플로마다 "입력을 어디에 넣는가"만 다르다 ─────────────


def nodes_of(wf, class_type):
    return [k for k, v in wf.items() if v.get("class_type") == class_type]


def title_of(wf, nid):
    return (wf[nid].get("_meta") or {}).get("title", "")


def single_ksampler(wf):
    ks_ids = nodes_of(wf, "KSampler")
    if not ks_ids:
        sys.exit("워크플로에서 KSampler 노드를 찾지 못했습니다.")
    if len(ks_ids) > 1:
        sys.exit("KSampler가 2개 이상입니다(하이레즈 픽스 등). "
                 "측정에는 KSampler 1개짜리 워크플로를 써 주세요.")
    return ks_ids[0]


def single_save(wf):
    save_ids = nodes_of(wf, "SaveImage")
    if len(save_ids) != 1:
        sys.exit(f"SaveImage 노드가 {len(save_ids)}개입니다. 1개여야 합니다.")
    return save_ids[0]


class Sd15Adapter:
    """예전 기본 7노드 워크플로. v1.2의 find_nodes/build와 같은 자리에 같은 값을 넣는다."""

    name = "sd15"

    def __init__(self, wf, a):
        self.wf = wf
        self.ks_id = single_ksampler(wf)
        ks = wf[self.ks_id]["inputs"]
        self.pos_id = ks["positive"][0]
        self.neg_id = ks["negative"][0]
        self.lat_id = ks["latent_image"][0]
        if wf[self.lat_id]["class_type"] != "EmptyLatentImage":
            sys.exit("KSampler의 latent 입력이 EmptyLatentImage가 아닙니다.")
        if wf[self.pos_id]["class_type"] != "CLIPTextEncode" or is_link(
                wf[self.pos_id]["inputs"].get("text")):
            sys.exit("positive 노드의 text 칸이 직접 입력이 아닙니다. sd15 어댑터로 잴 수 없는 워크플로입니다.")
        self.save_id = single_save(wf)
        if a.prompt_enhance is not None:
            sys.exit("--prompt-enhance는 krea2 워크플로에만 씁니다.")
        if a.megapixels is not None or a.multiple is not None:
            sys.exit("--megapixels/--multiple은 krea2 워크플로에만 씁니다. sd15는 --width/--height를 써 주세요.")
        lat = wf[self.lat_id]["inputs"]
        self.wf_res = f"{lat.get('width')}x{lat.get('height')}"
        self.W = a.width if a.width is not None else lat.get("width")
        self.H = a.height if a.height is not None else lat.get("height")
        if f"{self.W}x{self.H}" != self.wf_res:
            print(f"[주의] 워크플로 해상도 {self.wf_res} ≠ 측정 해상도 {self.W}x{self.H}. "
                  f"측정은 {self.W}x{self.H}로 합니다.")

    def build(self, prompt, seed, batch, prefix):
        w = copy.deepcopy(self.wf)
        w[self.pos_id]["inputs"]["text"] = prompt
        w[self.ks_id]["inputs"]["seed"] = seed
        w[self.lat_id]["inputs"].update(width=self.W, height=self.H, batch_size=batch)
        w[self.save_id]["inputs"]["filename_prefix"] = prefix
        return w

    def env(self):
        ks = self.wf[self.ks_id]["inputs"]
        return {
            "checkpoint": next((self.wf[k]["inputs"].get("ckpt_name")
                                for k in nodes_of(self.wf, "CheckpointLoaderSimple")), None),
            "negative_prompt": self.wf[self.neg_id]["inputs"].get("text"),
            "steps": ks.get("steps"), "cfg": ks.get("cfg"),
            "sampler": ks.get("sampler_name"), "scheduler": ks.get("scheduler"),
            "denoise": ks.get("denoise"),
            "resolution": f"{self.W}x{self.H}", "workflow_resolution": self.wf_res,
        }

    def row_extra(self):
        return {"prompt_enhance": ""}

    def preview_ids(self):
        return []


class Krea2Adapter:
    """ComfyUI 공식 템플릿 Text to Image (Krea-2 Turbo)를 Export (API)한 워크플로.

    템플릿의 연결(스위치 · 텍스트 생성 · 해상도 선택기)은 건드리지 않고
    맨 앞의 값 노드(사용자 프롬프트, prompt_enhance 스위치)와 KSampler 시드만 바꾼다.
    --megapixels/--multiple을 주면 해상도 선택기의 그 값도 바꾼다.
    """

    name = "krea2"

    def __init__(self, wf, a):
        self.wf = wf
        self.ks_id = single_ksampler(wf)
        self.save_id = single_save(wf)
        ks = wf[self.ks_id]["inputs"]
        self.lat_id = ks["latent_image"][0]
        if wf[self.lat_id]["class_type"] != "EmptyLatentImage":
            sys.exit("KSampler의 latent 입력이 EmptyLatentImage가 아닙니다.")

        def by_title(class_type, needle):
            hits = [k for k in nodes_of(wf, class_type) if needle in title_of(wf, k)]
            if len(hits) != 1:
                sys.exit(f"'{needle}' 제목의 {class_type} 노드가 {len(hits)}개입니다. "
                         "공식 템플릿을 Export (API)한 파일인지 확인해 주세요.")
            return hits[0]

        self.user_id = by_title("PrimitiveStringMultiline", "User Prompt")
        self.enhance_id = by_title("PrimitiveBoolean", "Refine Prompt")
        self.lora_id = by_title("PrimitiveBoolean", "Enable LoRA")
        if wf[self.lora_id]["inputs"].get("value") is not False:
            sys.exit("워크플로의 LoRA 스위치가 켜져 있습니다. 측정 조건은 LoRA 끔입니다. "
                     "끈 상태로 다시 Export (API) 해 주세요.")
        if not is_link(wf[ks["positive"][0]]["inputs"].get("text")):
            sys.exit("positive 노드가 스위치와 연결되어 있지 않습니다. 템플릿이 바뀌었는지 확인해 주세요.")
        self.textgen_ids = nodes_of(wf, "TextGenerate")
        self.preview = nodes_of(wf, "PreviewAny")
        self.res_ids = nodes_of(wf, "ResolutionSelector")

        if a.width is not None or a.height is not None:
            sys.exit("krea2는 템플릿의 해상도 선택기로 잽니다. --width/--height 대신 --megapixels를 써 주세요.")
        lat = wf[self.lat_id]["inputs"]
        if not (is_link(lat.get("width")) and is_link(lat.get("height"))):
            sys.exit("빈 잠재 이미지의 가로·세로가 해상도 선택기와 연결되어 있지 않습니다.")
        self.res_override = {k: v for k, v in (("megapixels", a.megapixels), ("multiple", a.multiple))
                             if v is not None}
        if self.res_override:
            if len(self.res_ids) != 1:
                sys.exit(f"ResolutionSelector 노드가 {len(self.res_ids)}개입니다. 1개여야 합니다.")
            wf[self.res_ids[0]]["inputs"].update(self.res_override)
        if a.prompt_enhance is None:
            sys.exit("krea2는 --prompt-enhance on 또는 off를 꼭 적어 주세요. (템플릿 기본값은 on)")
        self.enhance = a.prompt_enhance == "on"

    def build(self, prompt, seed, batch, prefix):
        w = copy.deepcopy(self.wf)
        w[self.user_id]["inputs"]["value"] = prompt
        w[self.enhance_id]["inputs"]["value"] = self.enhance
        w[self.ks_id]["inputs"]["seed"] = seed
        w[self.lat_id]["inputs"]["batch_size"] = batch
        w[self.save_id]["inputs"]["filename_prefix"] = prefix
        return w

    def env(self):
        wf = self.wf
        ks = wf[self.ks_id]["inputs"]

        def first_inputs(ct):
            ids = nodes_of(wf, ct)
            return wf[ids[0]]["inputs"] if ids else {}

        unet, clip, vae = first_inputs("UNETLoader"), first_inputs("CLIPLoader"), first_inputs("VAELoader")
        res = wf[self.res_ids[0]]["inputs"] if self.res_ids else {}
        tg = wf[self.textgen_ids[0]]["inputs"] if self.textgen_ids else {}
        return {
            "diffusion_model": unet.get("unet_name"), "weight_dtype": unet.get("weight_dtype"),
            "text_encoder": clip.get("clip_name"), "text_encoder_type": clip.get("type"),
            "vae": vae.get("vae_name"),
            "negative_prompt": "(ConditioningZeroOut: 네거티브 없음)",
            "steps": ks.get("steps"), "cfg": ks.get("cfg"),
            "sampler": ks.get("sampler_name"), "scheduler": ks.get("scheduler"),
            "denoise": ks.get("denoise"),
            "resolution": "템플릿 해상도 선택기 (실제 크기는 CSV image_wh)",
            "resolution_selector": {k: v for k, v in res.items() if not is_link(v)},
            "resolution_override": self.res_override,  # 워크플로 파일의 값과 다르게 준 것 (없으면 {})
            "prompt_enhance": self.enhance,
            "lora": False,
            "text_generate": {k: v for k, v in tg.items() if not is_link(v)},
        }

    def row_extra(self):
        return {"prompt_enhance": "on" if self.enhance else "off"}

    def preview_ids(self):
        return self.preview


def pick_adapter(wf, a):
    if "nodes" in wf:
        sys.exit("일반 저장 형식입니다. Workflow → Export (API) 로 다시 저장해 주세요.")
    kind = a.adapter
    if kind == "auto":
        if nodes_of(wf, "CheckpointLoaderSimple"):
            kind = "sd15"
        elif any("krea2" in str(wf[k]["inputs"].get("unet_name", ""))
                 for k in nodes_of(wf, "UNETLoader")):
            kind = "krea2"
        else:
            sys.exit("워크플로 종류를 알아내지 못했습니다. --adapter sd15 또는 krea2를 적어 주세요.")
    return (Sd15Adapter if kind == "sd15" else Krea2Adapter)(wf, a)


# ── 공통 측정부 ─────────────────────────────────────────


async def run_one(session, ws, base, client_id, workflow, ks_id, gpu_index):
    """한 장(또는 한 배치)을 넣고 끝날 때까지 잰다.

    total_sec의 시작·끝은 v1.x와 같다:
      시작 = /prompt 요청 직전, 끝 = 이 프롬프트의 'executing node=None' 메시지 도착.
    v2.0에서 더한 것은 기록뿐이다(노드별 시작 시각, 캐시로 건너뛴 노드).
    """
    mon = GpuMonitor(gpu_index)
    mon.start()
    t0 = time.perf_counter()
    async with session.post(f"{base}/prompt",
                            json={"prompt": workflow, "client_id": client_id}) as r:
        body = await r.json()
    if "prompt_id" not in body:
        mon.stop()
        return dict(total_sec="", sampling_its="", peak_vram_mb="", peak_power_w="",
                    peak_temp_c="", peak_ram_mb="", status="rejected",
                    error=json.dumps(body, ensure_ascii=False)[:300]), None, {}
    pid = body["prompt_id"]

    t_first = t_last = steps_max = None
    status, err = "ok", ""
    starts = []            # [(노드ID, 시작 시각)] 실행 순서대로
    cached = []
    t_exec_start = None
    while True:
        msg = await ws.receive(timeout=900)
        if msg.type == aiohttp.WSMsgType.BINARY:  # 미리보기 이미지
            continue
        if msg.type != aiohttp.WSMsgType.TEXT:
            status, err = "error", f"websocket closed ({msg.type})"
            break
        m = json.loads(msg.data)
        typ, data = m.get("type"), m.get("data") or {}
        if data.get("prompt_id") not in (None, pid):
            continue
        now = time.perf_counter()
        if typ == "progress" and data.get("node") in (None, ks_id):
            if data.get("value") == 1:
                t_first = now
            if data.get("value") == data.get("max"):
                t_last, steps_max = now, data.get("max")
        elif typ == "execution_start":
            t_exec_start = now
        elif typ == "execution_cached":
            cached = list(data.get("nodes") or [])
        elif typ == "execution_error":
            status = "error"
            err = (data.get("exception_message") or "").strip().splitlines()[0][:200]
        elif typ == "executing" and data.get("prompt_id") == pid:
            if data.get("node") is None:
                break
            starts.append((data["node"], now))
    t_end = time.perf_counter()
    total = t_end - t0
    mon.stop()

    # 노드별 걸린 시간 = 다음 노드가 시작할 때까지 (마지막 노드는 끝 신호까지)
    node_sec = {}
    for i, (nid, ts) in enumerate(starts):
        te = starts[i + 1][1] if i + 1 < len(starts) else t_end
        node_sec[nid] = round(node_sec.get(nid, 0) + (te - ts), 3)

    its = None
    if t_first and t_last and steps_max and steps_max > 1 and t_last > t_first:
        its = (steps_max - 1) / (t_last - t_first)
    if status == "error" and "out of memory" in err.lower():
        status = "oom"
    res = dict(total_sec=round(total, 3), sampling_its=round(its, 3) if its else "",
               peak_vram_mb=mon.peak["vram"], peak_power_w=mon.peak["power"],
               peak_temp_c=mon.peak["temp"], peak_ram_mb=mon.peak["ram"], status=status, error=err)
    timing = dict(
        queue_sec=round(t_exec_start - t0, 3) if t_exec_start else "",
        node_sec=node_sec, cached_nodes=cached,
    )
    return res, pid, timing


def segments(wf, node_sec):
    """노드 종류별로 걸린 시간을 묶는다 (모델 로딩은 그 모델을 처음 쓰는 노드 시간에 들어간다)."""
    groups = {"encode_sec": ("CLIPTextEncode",), "llm_sec": ("TextGenerate",),
              "sampling_sec": ("KSampler",), "decode_sec": ("VAEDecode",)}
    out = {}
    for key, types in groups.items():
        hit = [s for nid, s in node_sec.items() if wf.get(nid, {}).get("class_type") in types]
        out[key] = round(sum(hit), 3) if hit else ""
    return out


async def collect_outputs(session, base, pid, preview_ids):
    """측정 구간 밖에서 실행 기록(/history)을 읽어 저장된 이미지 크기와 미리보기 텍스트를 가져온다."""
    info = {"image_wh": "", "image_files": [], "preview_text": {}}
    if not pid:
        return info
    try:
        async with session.get(f"{base}/history/{pid}") as r:
            hist = (await r.json()).get(pid, {})
    except Exception as e:
        info["history_error"] = str(e)
        return info
    outputs = hist.get("outputs", {})
    sizes = []
    for nid, out in outputs.items():
        for img in out.get("images", []) or []:
            if img.get("type") != "output":
                continue
            info["image_files"].append(f"{img.get('subfolder')}/{img.get('filename')}")
            q = urlencode({"filename": img.get("filename"), "subfolder": img.get("subfolder", ""),
                           "type": "output"})
            try:
                async with session.get(f"{base}/view?{q}") as r:
                    wh = png_size(await r.read())
                if wh:
                    sizes.append(f"{wh[0]}x{wh[1]}")
            except Exception:
                pass
        if nid in preview_ids:
            txt = out.get("text")
            if isinstance(txt, list):
                txt = "\n".join(str(t) for t in txt)
            info["preview_text"][nid] = txt
    info["image_wh"] = ";".join(sorted(set(sizes)))
    return info


ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def clean_log_line(line):
    """색 코드를 지우고, 사용자 폴더 경로를 %USERPROFILE%로 가린다 (결과 폴더가 공개 저장소로 가기 때문)."""
    line = ANSI.sub("", line)
    home = os.path.expanduser("~")
    if home and home != "~":
        for h in {home, home.replace("\\", "/"), home.replace("\\", "\\\\")}:
            line = re.sub(re.escape(h), "%USERPROFILE%", line, flags=re.IGNORECASE)
    return line


class ConsoleLog:
    """ComfyUI 콘솔 로그(/internal/logs/raw)를 측정 중간중간 받아 이어 붙인다."""

    def __init__(self, path):
        self.path = path
        self.seen = set()
        self.ok = True
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# ComfyUI console log, collected by frostlab_bench {BENCH_VERSION}\n")

    async def pull(self, session, base, marker=None):
        if not self.ok:
            return
        try:
            async with session.get(f"{base}/internal/logs/raw") as r:
                if r.status != 200:
                    raise RuntimeError(f"HTTP {r.status}")
                data = await r.json()
        except Exception as e:
            self.ok = False
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(f"# 콘솔 로그를 받지 못했습니다: {e}\n")
            return
        entries = data.get("entries", data) if isinstance(data, dict) else data
        lines = []
        for e in entries or []:
            key = (e.get("t"), e.get("m")) if isinstance(e, dict) else (None, str(e))
            if key in self.seen:
                continue
            self.seen.add(key)
            lines.append(key[1] if key[1] is not None else "")
        with open(self.path, "a", encoding="utf-8") as f:
            if marker:
                f.write(f"\n===== {marker} =====\n")
            for ln in lines:
                ln = clean_log_line(ln)
                f.write(ln if ln.endswith("\n") else ln + "\n")


FIELDS = ["gpu", "model", "prompt_enhance", "mode", "prompt_idx", "seed", "batch",
          "total_sec", "sec_per_image", "sampling_its",
          "queue_sec", "encode_sec", "llm_sec", "sampling_sec", "decode_sec",
          "cached_nodes", "image_wh",
          "peak_vram_mb", "peak_power_w", "peak_temp_c", "peak_ram_mb",
          "status", "error", "timestamp", "node_sec"]


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


async def main_async(a):
    with open(a.workflow, encoding="utf-8") as f:
        wf = json.load(f)
    ad = pick_adapter(wf, a)
    os.makedirs(a.out, exist_ok=True)
    label = a.gpu_label
    base = f"http://{a.server}"
    env_path = os.path.join(a.out, f"{label}_env.json")
    prompt_dir = os.path.join(a.out, f"{label}_prompts")
    if ad.preview_ids():
        os.makedirs(prompt_dir, exist_ok=True)
    console = ConsoleLog(os.path.join(a.out, f"{label}_console.txt"))

    async def one(prompt, seed, batch, prefix, tag):
        res, pid, timing = await run_one(session, ws, base, client_id,
                                         ad.build(prompt, seed, batch, prefix),
                                         ad.ks_id, a.gpu_index)
        # 여기부터는 측정 구간 밖
        outs = await collect_outputs(session, base, pid, ad.preview_ids())
        for nid, txt in outs["preview_text"].items():
            with open(os.path.join(prompt_dir, f"{tag}.txt"), "w", encoding="utf-8") as f:
                f.write(txt or "")
        await console.pull(session, base, marker=tag)
        extra = dict(queue_sec=timing.get("queue_sec", ""),
                     cached_nodes=" ".join(timing.get("cached_nodes", [])),
                     image_wh=outs["image_wh"],
                     node_sec=json.dumps(timing.get("node_sec", {}), ensure_ascii=False),
                     **segments(wf, timing.get("node_sec", {})))
        return res, extra

    async with aiohttp.ClientSession() as session:
        async with session.get(f"{base}/system_stats") as r:
            stats = await r.json()
        name, driver, vram_total, vram_before = smi(
            "name,driver_version,memory.total,memory.used", a.gpu_index)
        sysinfo = stats.get("system", {})
        env = {
            "label": label, "measured_at": now_iso(),
            "bench_version": BENCH_VERSION, "adapter": ad.name,
            "gpu": name, "driver": driver, "vram_total_mb": vram_total,
            "vram_used_before_mb": vram_before,
            "ram_total_mb": round(psutil.virtual_memory().total / 1024 ** 2) if psutil else None,
            "comfyui_version": sysinfo.get("comfyui_version"),
            "pytorch_version": sysinfo.get("pytorch_version"),
            "python_version": sysinfo.get("python_version"),
            **ad.env(),
            "prompts": PROMPTS, "seeds": SEEDS,
            "warmup_prompt": WARMUP_PROMPT, "warmup_seed": WARMUP_SEED,
            # 어떤 코드·워크플로로 잰 결과인지 남기는 지문
            "script_sha256": sha256_of(os.path.abspath(__file__)),
            "workflow_sha256": sha256_of(a.workflow),
        }
        print(json.dumps(env, ensure_ascii=False, indent=2))

        client_id = str(uuid.uuid4())
        async with session.ws_connect(f"ws://{a.server}/ws?clientId={client_id}",
                                      max_msg_size=0) as ws:
            await console.pull(session, base, marker="측정 시작 전")
            # 모델을 내리고(노드 캐시도 비워짐) '첫 실행(모델 로딩 포함)' 시간을 잰다. 중앙값에서는 뺀다.
            async with session.post(f"{base}/free",
                                    json={"unload_models": True, "free_memory": True}):
                pass
            await asyncio.sleep(2)
            # 모델을 내린 뒤의 VRAM 사용량 = 다른 프로그램(바탕화면, 모니터 등) 몫
            env["vram_used_idle_mb"] = smi("memory.used", a.gpu_index)[0]
            env["ram_used_idle_mb"] = ram_used_mb()  # 같은 시점의 PC 전체 RAM 사용량
            print(f"[모델 내린 뒤 VRAM 사용량] {env['vram_used_idle_mb']}MB")
            warm, wx = await one(WARMUP_PROMPT, WARMUP_SEED, 1,
                                 f"frostlab/{label}/warmup", "warmup")
            env["first_run_sec"] = warm["total_sec"]
            env["first_run_status"] = warm["status"]
            env["first_run_segments"] = {k: wx[k] for k in
                                         ("queue_sec", "encode_sec", "llm_sec",
                                          "sampling_sec", "decode_sec", "image_wh")}
            env["first_run_node_sec"] = json.loads(wx["node_sec"])
            env["console_log"] = console.ok
            with open(env_path, "w", encoding="utf-8") as f:
                json.dump(env, f, ensure_ascii=False, indent=2)
            print(f"[첫 실행·모델 로딩 포함] {warm['total_sec']}초 [{warm['status']}] "
                  f"{warm['error']} {wx['image_wh']}")
            if warm["status"] != "ok":
                sys.exit("첫 실행부터 실패했습니다. 위 오류 메시지를 확인해 주세요.")

            base_row = dict(gpu=label, model=ad.name, **ad.row_extra())

            if a.mode in ("speed", "all"):
                rows = []
                with open(os.path.join(a.out, f"{label}_speed.csv"), "w",
                          newline="", encoding="utf-8-sig") as f:
                    w = csv.DictWriter(f, fieldnames=FIELDS)
                    w.writeheader()
                    for pi, p in enumerate(PROMPTS):
                        for s in SEEDS:
                            r, x = await one(p, s, 1, f"frostlab/{label}/p{pi}_s{s}",
                                             f"p{pi}_s{s}")
                            row = dict(base_row, mode="speed", prompt_idx=pi, seed=s,
                                       batch=1, sec_per_image=r["total_sec"],
                                       timestamp=now_iso(), **r, **x)
                            w.writerow(row)
                            f.flush()
                            rows.append(row)
                            print(f"  p{pi} s{s}: {r['total_sec']}초 "
                                  f"(인코딩 {x['encode_sec']} / LLM {x['llm_sec']} / "
                                  f"샘플링 {x['sampling_sec']} / 디코드 {x['decode_sec']}), "
                                  f"{r['sampling_its']} it/s, VRAM {r['peak_vram_mb']}MB RAM {r['peak_ram_mb']}MB "
                                  f"{x['image_wh']} [{r['status']}] {r['error']}")
                ok = [r for r in rows if r["status"] == "ok"]
                if ok:
                    t = [r["total_sec"] for r in ok]
                    its = [r["sampling_its"] for r in ok if r["sampling_its"] != ""]
                    line = (f"\n[속도 요약] 성공 {len(ok)}/{len(rows)}장, 장당 중앙값 "
                            f"{statistics.median(t):.3f}초 (평균 {statistics.mean(t):.3f}, "
                            f"표준편차 {statistics.pstdev(t):.3f})")
                    if its:
                        line += f", 중앙값 {statistics.median(its):.2f} it/s"
                    # 프롬프트별 첫 장(텍스트 쪽이 캐시 안 된 장)과 나머지를 나눠 참고로 보여 준다
                    firsts = [r["total_sec"] for r in ok if r["seed"] == SEEDS[0]]
                    rest = [r["total_sec"] for r in ok if r["seed"] != SEEDS[0]]
                    if firsts and rest:
                        line += (f"\n  참고: 프롬프트별 첫 장 중앙값 {statistics.median(firsts):.3f}초"
                                 f" / 나머지 중앙값 {statistics.median(rest):.3f}초")
                    print(line)

            if a.mode in ("batch", "all"):
                with open(os.path.join(a.out, f"{label}_batch.csv"), "w",
                          newline="", encoding="utf-8-sig") as f:
                    w = csv.DictWriter(f, fieldnames=FIELDS)
                    w.writeheader()
                    for b in [int(x) for x in a.batches.split(",")]:
                        r, x = await one(PROMPTS[0], SEEDS[0], b,
                                         f"frostlab/{label}/batch{b}", f"batch{b}")
                        spi = round(r["total_sec"] / b, 3) if r["total_sec"] != "" else ""
                        row = dict(base_row, mode="batch", prompt_idx=0, seed=SEEDS[0],
                                   batch=b, sec_per_image=spi, timestamp=now_iso(), **r, **x)
                        w.writerow(row)
                        f.flush()
                        print(f"  batch {b}: {r['total_sec']}초 (장당 {spi}초), "
                              f"VRAM {r['peak_vram_mb']}MB RAM {r['peak_ram_mb']}MB {x['image_wh']} "
                              f"[{r['status']}] {r['error']}")
                        if r["status"] != "ok":
                            print("  → 실패 지점 도달, 배치 측정 중단")
                            break

    print(f"\n완료. 결과: {os.path.abspath(a.out)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gpu-label", required=True,
                    help="결과 파일 이름 앞부분. 예: sd15_512, krea2_enhance_on")
    ap.add_argument("--workflow", required=True, help="Export (API)로 저장한 json")
    ap.add_argument("--adapter", choices=["auto", "sd15", "krea2"], default="auto")
    ap.add_argument("--prompt-enhance", choices=["on", "off"], default=None,
                    help="krea2만. 템플릿의 프롬프트 늘리기 스위치 (기본값 on)")
    ap.add_argument("--server", default="127.0.0.1:8188")
    ap.add_argument("--gpu-index", default="0")
    ap.add_argument("--mode", choices=["speed", "batch", "all"], default="all")
    ap.add_argument("--batches", default="1,2,4,8")
    ap.add_argument("--out", default="frostlab_results")
    ap.add_argument("--width", type=int, default=None,
                    help="sd15만. 측정 해상도 가로 (기본: 워크플로 값)")
    ap.add_argument("--height", type=int, default=None,
                    help="sd15만. 측정 해상도 세로 (기본: 워크플로 값)")
    ap.add_argument("--megapixels", type=float, default=None,
                    help="krea2만. 해상도 선택기의 megapixels (기본: 워크플로 값 1)")
    ap.add_argument("--multiple", type=int, default=None,
                    help="krea2만. 해상도 선택기의 multiple (기본: 워크플로 값 8)")
    a = ap.parse_args()
    asyncio.run(main_async(a))


if __name__ == "__main__":
    main()
