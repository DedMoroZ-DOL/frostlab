"""Report 005 comparison grids (5 formats x 5 seeds per prompt)."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import os
# Paths: this file lives in frostlab_results/Report 005/_code
HERE = Path(__file__).resolve().parent
R = HERE.parent                                   # frostlab_results/Report 005
IMG = Path(os.environ["FROSTLAB_IMG"]) if "FROSTLAB_IMG" in os.environ else HERE.parents[3] / "ComfyUI-Shared" / "output" / "frostlab"
OUT = R / "figures"
def font(size, bold):
    for p, i in (("/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc" % ("Bold" if bold else "Regular"), 1),
                 ("C:/Windows/Fonts/malgun%s.ttf" % ("bd" if bold else ""), 0)):
        if os.path.exists(p):
            return ImageFont.truetype(p, size, index=i)
    return ImageFont.load_default()
B, Rg = font(26, True), font(22, False)
ROWS=[("krea2_bf16","BF16","덤","extra"),("krea2_fp8s","FP8 Scaled","기준","baseline"),("krea2_int8","INT8 ConvRot","",""),("krea2_mxfp8","MXFP8","",""),("krea2_nvfp4","NVFP4","","")]
P=[("landscape","풍경","Landscape"),("stilllife","정물","Still life"),("interior","실내","Interior")]
C,L,H=400,250,60
for i,(slug,ko,en) in enumerate(P):
  for lang in("ko","en"):
    im=Image.new("RGB",(L+5*C,H+5*C),"white"); d=ImageDraw.Draw(im)
    d.text((16,16),ko if lang=="ko" else en,font=B,fill="#191919")
    for j,s in enumerate(range(1001,1006)): d.text((L+j*C+C//2,H//2),(f"시드 {s}" if lang=="ko" else f"seed {s}"),font=Rg,fill="#666666",anchor="mm")
    for r,(fold,name,nk,ne) in enumerate(ROWS):
      y=H+r*C
      d.text((16,y+C//2-16),name,font=B,fill="#191919",anchor="lm")
      tag=nk if lang=="ko" else ne
      if tag: d.text((16,y+C//2+20),f"({tag})",font=Rg,fill="#666666",anchor="lm")
      for j,s in enumerate(range(1001,1006)):
        im.paste(Image.open(f"{IMG}/{fold}/p{i}_s{s}_00001_.png").convert("RGB").resize((C,C),Image.LANCZOS),(L+j*C,y))
    im.save(f"{OUT}/r005_prec_{slug}{'' if lang=='ko' else '(en)'}.jpg",quality=90)
