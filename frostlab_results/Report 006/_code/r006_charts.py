"""Report 006 graphs (Korean and English) and figures/summary.json. Reads the measured CSVs. Written by Claude."""
import csv, json, os, statistics as S
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

HERE = Path(__file__).resolve().parent
R = HERE.parent                       # frostlab_results/Report 006
OUT = R / "figures"; OUT.mkdir(exist_ok=True)
for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgunbd.ttf"):
    if os.path.exists(f): fm.fontManager.addfont(f)
_n = {f.name for f in fm.fontManager.ttflist}
plt.rcParams["font.family"] = next((n for n in ("Noto Sans CJK JP", "Malgun Gothic") if n in _n), "sans-serif")
plt.rcParams["axes.unicode_minus"] = False
ACC, GREY, LGREY, TXT, TXT2, GRID = "#257de0", "#9a9a9a", "#cfcfcf", "#191919", "#666666", "#e6e6e6"

RUNS = ["krea2_mp100", "krea2_m8_mp125", "krea2_m16_mp125", "krea2_m8_mp150", "krea2_m16_mp150", "krea2_m8_mp175",
        "krea2_m16_mp175", "krea2_m8_mp200", "krea2_m16_mp200", "krea2_mp100_end", "krea2_m16_mp050", "krea2_m16_mp300", "krea2_m16_mp400"]
D = {}
for r in RUNS:
    rows = list(csv.DictReader(open(R / r / f"{r}_speed.csv", encoding="utf-8-sig")))
    env = json.load(open(R / r / f"{r}_env.json", encoding="utf-8"))
    m = lambda k: S.median(float(x[k]) for x in rows)
    mx = lambda k: max(float(x[k]) for x in rows)
    w = int(rows[0]["image_wh"].split("x")[0])
    D[r] = dict(side=w, px=w * w / 1024 ** 2, sampling=m("sampling_sec"), total=m("total_sec"), power_max=mx("peak_power_w"), temp_max=mx("peak_temp_c"),
                vram_max_gb=mx("peak_vram_mb") / 1024, vram_comfy_gb=(mx("peak_vram_mb") - float(env["vram_used_idle_mb"])) / 1024,
                ram_added_gb=(m("peak_ram_mb") - float(env["ram_used_idle_mb"])) / 1024)
b = D["krea2_mp100"]["sampling"]
for d in D.values(): d["ratio"] = d["sampling"] / b
json.dump({k: {a: round(v, 4) for a, v in d.items()} for k, d in D.items()}, open(OUT / "summary.json", "w", encoding="utf-8"), indent=1)

SEQ = [("0.5", "krea2_m16_mp050", 1), ("1.0", "krea2_mp100", 0), ("1.25", "krea2_m16_mp125", 0), ("1.5", "krea2_m16_mp150", 0),
       ("1.75", "krea2_m16_mp175", 0), ("2.0", "krea2_m16_mp200", 0), ("3.0", "krea2_m16_mp300", 1), ("4.0", "krea2_m16_mp400", 1)]
T = {"ko": dict(t1="픽셀이 4배가 되자 시간은 5.2배가 됐습니다", s1="Krea 2 Turbo, FP8 Scaled, 8단계, multiple 16 · 샘플링 시간 중앙값(크기마다 15장) · RTX 5070 Ti",
                x="픽셀 수 (1024×1024 = 1)", y="샘플링 시간 (초)", line="픽셀 수만큼만 늘어난다면", main="본 측정", ex="덤", sec="초", base="기준", times="배",
                t2="VRAM은 어느 크기에서나 거의 가득 찼고, RAM은 4.0에서 가장 많이 늘었습니다", s2="최대 VRAM(15장 중 최대)과 그리는 동안 늘어난 PC 전체 RAM(장별 최대치의 중앙값 - 쉬고 있을 때) · multiple 16",
                v="최대 VRAM", r="늘어난 RAM", card="카드 VRAM 16GB", mp="megapixels"),
     "en": dict(t1="4x the pixels took 5.2x the time", s1="Krea 2 Turbo, FP8 Scaled, 8 steps, multiple 16 · median sampling time (15 images per size) · RTX 5070 Ti",
                x="Pixels (1024×1024 = 1)", y="Sampling time (s)", line="If time grew only with pixels", main="main runs", ex="extra", sec=" s", base="baseline", times="x",
                t2="VRAM was nearly full at every size; added RAM was highest at 4.0", s2="Peak VRAM (max of 15) and added system RAM while generating (median of per-image peaks minus idle) · multiple 16",
                v="Peak VRAM", r="Added RAM", card="16 GB card", mp="megapixels")}
def frame(ax):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(LGREY); ax.tick_params(colors=TXT2, length=0); ax.set_axisbelow(True)
def head(fig, a, c):
    fig.text(0.02, 0.95, a, fontsize=15, fontweight="bold", color=TXT, va="top"); fig.text(0.02, 0.885, c, fontsize=9.5, color=TXT2, va="top")
for lang, t in T.items():
    sfx = "" if lang == "ko" else "(en)"
    fig, ax = plt.subplots(figsize=(10, 5.8), dpi=150); fig.subplots_adjust(left=.08, right=.96, top=.8, bottom=.12); head(fig, t["t1"], t["s1"])
    ax.plot([0, 4.2], [0, 4.2 * b], color=GREY, lw=1.2, ls=(0, (4, 3)), label=t["line"])
    ax.plot([D[r]["px"] for _, r, _ in SEQ], [D[r]["sampling"] for _, r, _ in SEQ], color=ACC, lw=1.8, zorder=2)
    for e, l in ((0, t["main"]), (1, t["ex"])):
        q = [D[r] for _, r, k in SEQ if k == e]
        ax.scatter([d["px"] for d in q], [d["sampling"] for d in q], s=70, color="white" if e else ACC, edgecolor=ACC, linewidth=1.8, zorder=3, label=l)
    for m, r, e in SEQ:
        if m in ("1.25", "1.5", "1.75"): continue
        d = D[r]; tag = t["base"] if m == "1.0" else f'{d["ratio"]:.2f}{t["times"]}'
        ax.annotate(f'{m}: {d["sampling"]:.1f}{t["sec"]} ({tag})', (d["px"], d["sampling"]), xytext=(-9, 7), textcoords="offset points", ha="right", fontsize=10, color=TXT)
    ax.set_xlim(0, 4.25); ax.set_ylim(0, 51); ax.set_xlabel(t["x"], color=TXT2); ax.set_ylabel(t["y"], color=TXT2)
    ax.grid(True, color=GRID); ax.legend(frameon=False, loc="lower right", fontsize=9.5); frame(ax)
    fig.savefig(OUT / f"r006_time{sfx}.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5.4), dpi=150); fig.subplots_adjust(left=.07, right=.97, top=.76, bottom=.12); head(fig, t["t2"], t["s2"])
    for i, (m, r, e) in enumerate(SEQ):
        for dx, k, al, lb in ((-.19, "vram_max_gb", 1, t["v"]), (.19, "ram_added_gb", .4, t["r"])):
            ax.bar(i + dx, D[r][k], .35, color=ACC, alpha=al, label=lb if i == 0 else None); ax.text(i + dx, D[r][k] + (-.75 if k == "vram_max_gb" else .25), f"{D[r][k]:.1f}", ha="center", fontsize=9, color="white" if k == "vram_max_gb" else TXT)
    ax.axhline(16, color=TXT2, lw=1, ls=(0, (3, 3))); ax.text(-.5, 16.45, t["card"], fontsize=9, color=TXT2)
    ax.set_xticks(range(len(SEQ)), [m + (f"\n({t['ex']})" if e else f"\n({t['base']})" if m == "1.0" else "") for m, _, e in SEQ], color=TXT)
    ax.set_ylim(0, 20); ax.set_yticks([0, 4, 8, 12, 16]); ax.set_ylabel("GB", color=TXT2); ax.yaxis.grid(True, color=GRID); ax.legend(frameon=False, loc="upper center", ncol=2, fontsize=9.5); frame(ax)
    fig.savefig(OUT / f"r006_memory{sfx}.png"); plt.close(fig)
for k, d in D.items(): print(k, {a: round(v, 3) for a, v in d.items()})
