"""Report 005 graphs (Korean and English). Reads the measured CSVs and output images."""
import csv, json, statistics as S, os
import numpy as np, cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

from pathlib import Path
import os
# Paths: this file lives in frostlab_results/Report 005/_code
HERE = Path(__file__).resolve().parent
R = HERE.parent                                   # frostlab_results/Report 005
IMG = Path(os.environ["FROSTLAB_IMG"]) if "FROSTLAB_IMG" in os.environ else HERE.parents[3] / "ComfyUI-Shared" / "output" / "frostlab"
OUT = R / "figures"
OUT.mkdir(exist_ok=True)

for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    if os.path.exists(f):
        fm.fontManager.addfont(f)
if os.path.exists("C:/Windows/Fonts/malgun.ttf"):
    fm.fontManager.addfont("C:/Windows/Fonts/malgun.ttf")
_names = {f.name for f in fm.fontManager.ttflist}
plt.rcParams["font.family"] = next((n for n in ("Noto Sans CJK JP", "Malgun Gothic") if n in _names), "sans-serif")
plt.rcParams["axes.unicode_minus"] = False

ACC, GREY, LGREY, TXT, TXT2, GRID = "#257de0", "#9a9a9a", "#cfcfcf", "#191919", "#666666", "#e6e6e6"

# label, folder, display name, file size (GiB, as Explorer shows)
F = [("fp8s", "krea2_fp8s", "FP8 Scaled", 12.2),
     ("int8", "krea2_int8", "INT8 ConvRot", 12.5),
     ("mxfp8", "krea2_mxfp8", "MXFP8", 12.6),
     ("nvfp4", "krea2_nvfp4", "NVFP4", 7.14),
     ("bf16", "krea2_bf16", "BF16", 24.4)]

D = {}
for k, folder, name, size in F:
    rows = list(csv.DictReader(open(f"{R}/{folder}/{folder}_speed.csv", encoding="utf-8-sig")))
    env = json.load(open(f"{R}/{folder}/{folder}_env.json", encoding="utf-8"))
    D[k] = dict(name=name, size=size,
                samp=S.median(float(r["sampling_sec"]) for r in rows),
                total=S.median(float(r["total_sec"]) for r in rows),
                vram=max(float(r["peak_vram_mb"]) for r in rows) / 1024,
                idle=float(env["vram_used_idle_mb"]) / 1024)

def load(folder, i, s):
    return cv2.imread(f"{IMG}/{folder}/p{i}_s{s}_00001_.png")

def dist(a, b):
    return np.abs(a.astype(np.int16) - b.astype(np.int16)).mean()

for k, folder, *_ in F:
    if k == "bf16":
        D[k]["dist"] = 0.0
        continue
    D[k]["dist"] = S.mean(dist(load(folder, i, s), load("krea2_bf16", i, s))
                          for i in range(3) for s in range(1001, 1006))

base = D["fp8s"]["samp"]
for k in D:
    D[k]["ratio"] = D[k]["samp"] / base
json.dump(D, open(OUT / "summary.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

T = {
 "ko": dict(
  time_title="INT8 ConvRot이 가장 빨랐습니다: FP8 Scaled보다 샘플링 40% 짧음",
  time_sub="Krea 2 Turbo, 1024×1024, 8단계 · 샘플링 시간 중앙값(15장) · RTX 5070 Ti",
  time_x="샘플링 시간 (초)", base="기준", extra="덤",
  vram_title="파일 크기는 7.1~24.4GB로 달랐지만, 최대 VRAM은 14.4~15.4GB",
  vram_sub="모델 파일 크기와 측정 중 최대 VRAM(15장 중 최대) · VRAM 16GB 카드",
  file="모델 파일 크기", peak="최대 VRAM", card="카드 VRAM 16GB", unit="GB",
  q_title="INT8 ConvRot은 가장 빠르면서 BF16 그림에 가장 가까웠습니다",
  q_sub="같은 시드끼리 BF16 그림과의 픽셀 평균 차이(0~255, 15장 평균) · 아래쪽일수록 BF16에 가까움",
  q_x="샘플링 시간 중앙값 (초)", q_y="BF16과의 픽셀 차이", q_ref="BF16",
  g_title="5070 Ti에서는 MXFP8·NVFP4가 FP8 Scaled보다 느리지 않았습니다",
  g_sub="샘플링 시간, FP8 Scaled를 1로 둔 비율 · 4060 Ti는 Krea 2 Turbo Formats Benchmark(Merserk, CC BY 4.0) 공개값을 환산, 측정 방법이 다름",
  g_y="FP8 Scaled 대비 시간", mine="RTX 5070 Ti (내 PC)",
  g4060="RTX 4060 Ti 16GB"),
 "en": dict(
  time_title="INT8 ConvRot was fastest: 40% less sampling time than FP8 Scaled",
  time_sub="Krea 2 Turbo, 1024×1024, 8 steps · median sampling time (15 images) · RTX 5070 Ti",
  time_x="Sampling time (s)", base="baseline", extra="extra",
  vram_title="File sizes ranged 7.1–24.4 GB, peak VRAM only 14.4–15.4 GB",
  vram_sub="Model file size and peak VRAM during the run (max of 15 images) · 16 GB card",
  file="Model file size", peak="Peak VRAM", card="16 GB card", unit="GB",
  q_title="INT8 ConvRot was both the fastest and the closest to BF16",
  q_sub="Mean pixel difference from the BF16 image with the same seed (0–255, 15 images) · lower = closer to BF16",
  q_x="Median sampling time (s)", q_y="Pixel difference from BF16", q_ref="BF16",
  g_title="On the 5070 Ti, MXFP8 and NVFP4 were no slower than FP8 Scaled",
  g_sub="Sampling time relative to FP8 Scaled = 1 · 4060 Ti: converted from Krea 2 Turbo Formats Benchmark (Merserk, CC BY 4.0), different methods",
  g_y="Time vs FP8 Scaled", mine="RTX 5070 Ti (my PC)",
  g4060="RTX 4060 Ti 16GB"),
}

def frame(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(LGREY)
    ax.tick_params(colors=TXT2, length=0)

def head(fig, t, title, sub):
    fig.text(0.02, 0.95, title, fontsize=15, fontweight="bold", color=TXT, va="top")
    fig.text(0.02, 0.885, sub, fontsize=10, color=TXT2, va="top")

order = ["int8", "nvfp4", "fp8s", "mxfp8", "bf16"]

for lang, t in T.items():
    sfx = "" if lang == "ko" else "(en)"
    # 1. time
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=150)
    fig.subplots_adjust(left=0.17, right=0.93, top=0.78, bottom=0.12)
    head(fig, t, t["time_title"], t["time_sub"])
    ys = list(range(len(order)))[::-1]
    for y, k in zip(ys, order):
        c = ACC if k == "int8" else (LGREY if k == "bf16" else GREY)
        ax.barh(y, D[k]["samp"], height=0.55, color=c, hatch="//" if k == "bf16" else None,
                edgecolor="white" if k != "bf16" else GREY, linewidth=0)
        ax.text(D[k]["samp"] + 0.15, y, f'{D[k]["samp"]:.2f}초  ({D[k]["ratio"]:.2f})' if lang == "ko"
                else f'{D[k]["samp"]:.2f} s  ({D[k]["ratio"]:.2f})', va="center", fontsize=10, color=TXT)
    lab = {k: D[k]["name"] + (f'  ({t["base"]})' if k == "fp8s" else f'  ({t["extra"]})' if k == "bf16" else "") for k in order}
    ax.set_yticks(ys, [lab[k] for k in order], color=TXT, fontsize=10)
    ax.set_xlim(0, 15)
    ax.set_xlabel(t["time_x"], color=TXT2)
    ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    frame(ax)
    fig.savefig(f"{OUT}/r005_time{sfx}.png"); plt.close(fig)

    # 2. file size vs peak VRAM
    o2 = ["nvfp4", "fp8s", "int8", "mxfp8", "bf16"]
    fig, ax = plt.subplots(figsize=(10, 5.4), dpi=150)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.76, bottom=0.12)
    head(fig, t, t["vram_title"], t["vram_sub"])
    x = np.arange(len(o2)); w = 0.36
    for i, k in enumerate(o2):
        ax.bar(i - w/2, D[k]["size"], w, color=ACC, alpha=0.35, label=t["file"] if i == 0 else None)
        ax.bar(i + w/2, D[k]["vram"], w, color=ACC, label=t["peak"] if i == 0 else None)
        ax.text(i - w/2, D[k]["size"] + 0.3, f'{D[k]["size"]:.1f}', ha="center", fontsize=9, color=TXT2)
        ax.text(i + w/2, D[k]["vram"] + 0.3, f'{D[k]["vram"]:.1f}', ha="center", fontsize=9, color=TXT)
    ax.axhline(16, color=TXT2, lw=1, ls=(0, (3, 3)))
    ax.text(-0.55, 16.4, t["card"], ha="left", fontsize=9, color=TXT2)
    ax.set_xticks(x, [D[k]["name"] + (f'\n({t["extra"]})' if k == "bf16" else "") for k in o2], color=TXT)
    ax.set_ylabel(t["unit"], color=TXT2); ax.set_ylim(0, 27)
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper center", ncol=2, fontsize=9, bbox_to_anchor=(0.5, 1.02))
    frame(ax); ax.spines["left"].set_visible(False)
    fig.savefig(f"{OUT}/r005_vram{sfx}.png"); plt.close(fig)

    # 3. speed vs closeness to BF16
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.78, bottom=0.12)
    head(fig, t, t["q_title"], t["q_sub"])
    for k in ["fp8s", "int8", "mxfp8", "nvfp4"]:
        c = ACC if k == "int8" else GREY
        ax.scatter(D[k]["samp"], D[k]["dist"], s=90, color=c, zorder=3, edgecolor="white", linewidth=2)
        ax.annotate(f'{D[k]["name"]}  {D[k]["dist"]:.1f}', (D[k]["samp"], D[k]["dist"]),
                    xytext=(10, -4 if k != "mxfp8" else 6), textcoords="offset points", fontsize=10, color=TXT)
    ax.scatter(D["bf16"]["samp"], 0, s=90, marker="D", facecolor="white", edgecolor=GREY, linewidth=1.5, zorder=3)
    ax.annotate(t["q_ref"], (D["bf16"]["samp"], 0), xytext=(0, 10), textcoords="offset points",
                ha="center", fontsize=10, color=TXT2)
    ax.set_xlim(0, 14); ax.set_ylim(-1, 24)
    ax.set_xlabel(t["q_x"], color=TXT2); ax.set_ylabel(t["q_y"], color=TXT2)
    ax.grid(True, color=GRID); ax.set_axisbelow(True)
    frame(ax)
    fig.savefig(f"{OUT}/r005_quality{sfx}.png"); plt.close(fig)

    # 4. two GPUs (relative sampling time)
    # RTX 4060 Ti: Krea 2 Turbo Formats Benchmark Contributors (Merserk), CC BY 4.0,
    # https://huggingface.co/datasets/Merserk/Krea-2-Turbo-Checkpoint-Format-Benchmark
    # Their published sampling times (s) converted to ratios to their FP8 Scaled.
    other = {"4060": {"int8": 12.417/19.503, "mxfp8": 31.929/19.503, "nvfp4": 24.925/19.503, "bf16": 25.783/19.503}}
    o4 = ["int8", "mxfp8", "nvfp4", "bf16"]
    fig, ax = plt.subplots(figsize=(10, 5.4), dpi=150)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.76, bottom=0.12)
    head(fig, t, t["g_title"], t["g_sub"])
    x = np.arange(len(o4)); w = 0.34
    ser = [(t["g4060"], [other["4060"][k] for k in o4], LGREY),
           (t["mine"], [D[k]["ratio"] for k in o4], ACC)]
    for j, (nm, vals, c) in enumerate(ser):
        xs = x + (j - 0.5) * w
        ax.bar(xs, vals, w * 0.92, color=c, label=nm)
        for xi, v in zip(xs, vals):
            ax.text(xi, v + 0.03, f"{v:.2f}", ha="center", fontsize=9, color=TXT if j == 1 else TXT2)
    ax.axhline(1, color=TXT2, lw=1, ls=(0, (3, 3)))
    ax.text(-0.5, 1.03, "FP8 Scaled = 1", ha="left", fontsize=9, color=TXT2)
    ax.set_xticks(x, [D[k]["name"] for k in o4], color=TXT)
    ax.set_ylabel(t["g_y"], color=TXT2); ax.set_ylim(0, 2.05)
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper center", ncol=2, fontsize=9, bbox_to_anchor=(0.5, 1.02))
    frame(ax); ax.spines["left"].set_visible(False)
    fig.savefig(f"{OUT}/r005_gpus{sfx}.png"); plt.close(fig)

print(json.dumps({k: {a: round(b, 3) if isinstance(b, float) else b for a, b in v.items()} for k, v in D.items()}, ensure_ascii=False, indent=1))
