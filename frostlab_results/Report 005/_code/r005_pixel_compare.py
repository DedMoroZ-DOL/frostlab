"""Report 005 pixel checks.

1. Same-image check: FP8 Scaled (run order 2) vs FP8 Scaled again (run order 6),
   15 pairs, every RGB value compared. Also smoke-test image vs main-run image per format.
2. Mean absolute pixel difference (0-255) from the BF16 image with the same seed.
PNG metadata differs between files, so pixels are compared, not file bytes.
"""
from pathlib import Path
import os, statistics as S
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
IMG = Path(os.environ["FROSTLAB_IMG"]) if "FROSTLAB_IMG" in os.environ else HERE.parents[3] / "ComfyUI-Shared" / "output" / "frostlab"
SEEDS = range(1001, 1006)
PROMPTS = {0: "landscape", 1: "still life", 2: "interior"}

def px(folder, name):
    return np.asarray(Image.open(IMG / folder / name).convert("RGB"))

def img(folder, i, s):
    return px(folder, f"p{i}_s{s}_00001_.png")

same = 0
for i in PROMPTS:
    for s in SEEDS:
        a, b = img("krea2_fp8s", i, s), img("krea2_fp8s_end", i, s)
        ok = a.shape == b.shape and np.array_equal(a, b)
        same += ok
        print(f"fp8s vs fp8s_end p{i} s{s}: {'identical' if ok else 'DIFFERENT %d px' % int((a != b).any(-1).sum())}")
print(f"identical pairs: {same}/15\n")

for k in ("fp8s", "int8", "mxfp8", "nvfp4"):
    a, b = px(f"smoke_{k}", "batch1_00001_.png"), img(f"krea2_{k}", 0, 1001)
    print(f"smoke_{k} vs krea2_{k} p0 s1001: {'identical' if np.array_equal(a, b) else 'DIFFERENT'}")
print()

print("mean |pixel - BF16| (0-255), lower = closer")
for k in ("int8", "fp8s", "mxfp8", "nvfp4"):
    per = {i: S.mean(float(np.abs(img(f"krea2_{k}", i, s).astype(np.int16) - img("krea2_bf16", i, s).astype(np.int16)).mean())
                     for s in SEEDS) for i in PROMPTS}
    print(f"{k:6}", "  ".join(f"{PROMPTS[i]} {v:.2f}" for i, v in per.items()), f"  all {S.mean(per.values()):.2f}")
