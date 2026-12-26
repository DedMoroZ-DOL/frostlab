"""Report 006 comparison pictures: sizes x seeds, and the image edges at multiple 8 and 16. Written by Claude."""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "figures"; OUT.mkdir(exist_ok=True)
IMG = Path(os.environ["FROSTLAB_IMG"]) if "FROSTLAB_IMG" in os.environ else HERE.parents[3] / "ComfyUI-Shared" / "output" / "frostlab"
def font(size, bold):
    for p, i in (("/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc" % ("Bold" if bold else "Regular"), 1), ("C:/Windows/Fonts/malgun%s.ttf" % ("bd" if bold else ""), 0)):
        if os.path.exists(p): return ImageFont.truetype(p, size, index=i)
    return ImageFont.load_default()
B, G = font(26, True), font(22, False)
P = [("landscape", "풍경", "Landscape"), ("stilllife", "정물", "Still life"), ("interior", "실내", "Interior")]
ROWS = [("krea2_m16_mp050", "0.5", "720×720", "덤", "extra"), ("krea2_mp100", "1.0", "1024×1024", "기준", "baseline"), ("krea2_m16_mp200", "2.0", "1456×1456", "", ""),
        ("krea2_m16_mp300", "3.0", "1776×1776", "덤", "extra"), ("krea2_m16_mp400", "4.0", "2048×2048", "덤", "extra")]
op = lambda f, p, s: Image.open(IMG / f / f"p{p}_s{s}_00001_.png").convert("RGB")
C, L, H = 400, 200, 60
for p, (slug, ko, en) in enumerate(P):
    cells = {(r[0], s): op(r[0], p, s).resize((C, C), Image.LANCZOS) for r in ROWS for s in range(1001, 1006)}
    for lang in ("ko", "en"):
        im = Image.new("RGB", (L + 5 * C, H + 5 * C), "white"); d = ImageDraw.Draw(im)
        d.text((16, 14), ko if lang == "ko" else en, font=B, fill="#191919")
        for j in range(5): d.text((L + j * C + C // 2, H // 2), f"{'시드' if lang == 'ko' else 'seed'} {1001 + j}", font=G, fill="#666666", anchor="mm")
        for i, (f, m, wh, k, e) in enumerate(ROWS):
            y = H + i * C; d.text((16, y + C // 2 - 30), m, font=B, fill="#191919", anchor="lm"); d.text((16, y + C // 2 + 4), wh, font=G, fill="#666666", anchor="lm")
            tag = k if lang == "ko" else e
            if tag: d.text((16, y + C // 2 + 36), f"({tag})", font=G, fill="#666666", anchor="lm")
            for j in range(5): im.paste(cells[f, 1001 + j], (L + j * C, y))
        im.save(OUT / f"r006_size_{slug}{'' if lang == 'ko' else '(en)'}.jpg", quality=90)
# edges: bottom-most rows, 8x, colours untouched
Z, CW, CH = 8, 120, 22
SEEDS = (1004, 1002, 1005)
def bottom(f, p, s, x):
    im = op(f, p, s); w, h = im.size; x = int(w * x); return im.crop((x, h - CH, x + CW, h)).resize((CW * Z, CH * Z), Image.NEAREST), im, x
T = {"ko": dict(t="multiple 8에서는 맨 끝에 띠가 생겼습니다", s="1.75메가픽셀, 풍경, 시드 1001 · 네모 친 아래 끝을 8배로 확대, 색은 손대지 않음", a="multiple 8 (1352×1352)", b="multiple 16 (1360×1360)", t2="장면마다 띠가 보이는 정도가 달랐습니다", s2="1.75메가픽셀, 위부터 시드 1004·1002·1005 · 아래 끝을 8배로 확대"),
     "en": dict(t="multiple 8 left a thin band at the very edge", s="1.75 megapixels, landscape, seed 1001 · boxed bottom edge at 8x, colors untouched", a="multiple 8 (1352×1352)", b="multiple 16 (1360×1360)", t2="How visible the band was depended on the scene", s2="1.75 megapixels, seeds 1004, 1002, 1005 from the top · bottom edge at 8x")}
for lang, t in T.items():
    sfx = "" if lang == "ko" else "(en)"
    W = 40 + 2 * 970; im = Image.new("RGB", (W, 1360), "white"); d = ImageDraw.Draw(im)
    d.text((20, 14), t["t"], font=font(34, True), fill="#191919"); d.text((20, 64), t["s"], font=G, fill="#666666")
    for j, (f, lab) in enumerate((("krea2_m8_mp175", t["a"]), ("krea2_m16_mp175", t["b"]))):
        z, full, x = bottom(f, 0, 1001, .30); X = 20 + j * 980; k = 960 / full.size[0]
        d.text((X, 110), lab, font=B, fill="#191919"); im.paste(full.resize((960, 960), Image.LANCZOS), (X, 150))
        d.rectangle((X + x * k, 150 + 960 - CH * k - 3, X + (x + CW) * k, 150 + 962), outline="#e02020", width=3)
        im.paste(z, (X, 1140)); d.rectangle((X - 2, 1138, X + CW * Z + 1, 1140 + CH * Z + 1), outline="#e02020", width=2)
    im.save(OUT / f"r006_edge_landscape{sfx}.png")
    rh = CH * Z + 20; im = Image.new("RGB", (150 + 2 * 980, 150 + 3 * rh), "white"); d = ImageDraw.Draw(im)
    d.text((20, 14), t["t2"], font=font(34, True), fill="#191919"); d.text((20, 64), t["s2"], font=G, fill="#666666")
    for j, (f, lab) in enumerate((("krea2_m8_mp175", t["a"]), ("krea2_m16_mp175", t["b"]))):
        d.text((150 + j * 980, 102), lab, font=B, fill="#191919")
        for p, (sl, ko, en) in enumerate(P):
            if j == 0: d.text((16, 145 + p * rh + CH * Z // 2), ko if lang == "ko" else en, font=G, fill="#191919", anchor="lm")
            im.paste(bottom(f, p, SEEDS[p], .30)[0], (150 + j * 980, 145 + p * rh))
    im.save(OUT / f"r006_edge_scenes{sfx}.png")
