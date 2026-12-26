"""Frost Lab image manifest: one row per generated image, read from the PNG itself.

ComfyUI stores the workflow it ran ("prompt" text chunk) inside every PNG it saves.
This script reads that workflow back, follows the switches, and writes what the image
was actually made with (model, seed, steps, size, prompt...) plus two hashes:

  file_sha256   - hash of the PNG file (changes if the file is re-saved)
  pixel_sha256  - hash of the decoded RGB pixels (same picture -> same hash)

Usage (from the frostlab folder):
  python frostlab_manifest.py "Report 006"     # one report
  python frostlab_manifest.py --all            # every "Report NNN" folder

Writes  frostlab_results/<Report>/image_manifest.csv  for each report, then rebuilds
        frostlab_results/image_manifest_all.csv       from all report files.

Which output folders belong to a report: every result folder in
frostlab_results/<Report>/ that has a *_env.json; the part before "_env.json" is
the output folder name under ComfyUI-Shared/output/frostlab.
Images are read from ComfyUI-Shared/output/frostlab (set FROSTLAB_IMG to change).
"""
import csv, hashlib, json, os, re, sys
from pathlib import Path

from PIL import Image

VERSION = "1.0"
HERE = Path(__file__).resolve().parent                      # frostlab
RESULTS = HERE / "frostlab_results"
IMG = Path(os.environ["FROSTLAB_IMG"]) if "FROSTLAB_IMG" in os.environ \
    else HERE.parent / "ComfyUI-Shared" / "output" / "frostlab"

COLUMNS = [
    "report", "run", "file", "kind", "prompt_idx", "seed_in_name", "image_no",
    "width", "height", "batch_size",
    "model_family", "model_file", "text_encoder", "vae",
    "seed", "steps", "cfg", "sampler", "scheduler", "denoise",
    "prompt_enhance", "lora", "lora_strength",
    "res_aspect", "res_megapixels",
    "positive_prompt", "negative_prompt",
    "file_bytes", "file_sha256", "pixel_sha256", "check",
]

NAME_RE = re.compile(r"^(?:p(?P<p>\d+)_s(?P<s>\d+)|(?P<other>[A-Za-z]+\d*))_(?P<n>\d+)_\.png$")


class Graph:
    """Follows links in a ComfyUI API prompt, choosing the live branch of each switch."""

    def __init__(self, prompt):
        self.p = prompt

    def node(self, link):
        return self.p.get(str(link[0])) if isinstance(link, list) else None

    def value(self, v, depth=0):
        """Literal value of an input, following links through simple nodes."""
        if not isinstance(v, list) or depth > 30:
            return v
        n = self.node(v)
        if n is None:
            return None
        ct, ins = n["class_type"], n["inputs"]
        if ct in ("PrimitiveBoolean", "PrimitiveString", "PrimitiveStringMultiline", "PrimitiveInt", "PrimitiveFloat"):
            return self.value(ins.get("value"), depth + 1)
        if ct == "ComfySwitchNode":
            return self.value(self.branch(n), depth + 1)
        if ct == "PreviewAny":
            return self.value(ins.get("source"), depth + 1)
        if ct == "StringConcatenate":
            a, b = self.value(ins.get("string_a"), depth + 1), self.value(ins.get("string_b"), depth + 1)
            if a is None or b is None:
                return None
            return f"{a}{ins.get('delimiter', '')}{b}"
        if ct == "TextGenerate":
            return "(generated at run time - not stored in the PNG)"
        return None

    def branch(self, switch_node):
        on = self.value(switch_node["inputs"].get("switch"))
        return switch_node["inputs"].get("on_true" if on else "on_false")

    def follow(self, link, want, through=("ComfySwitchNode",), depth=0):
        """Walk upstream from link until a node whose class is in want."""
        n = self.node(link)
        if n is None or depth > 30:
            return None
        if n["class_type"] in want:
            return n
        if n["class_type"] == "ComfySwitchNode":
            return self.follow(self.branch(n), want, through, depth + 1)
        for key in ("model", "clip", "conditioning", "samples", "vae"):
            if key in n["inputs"] and isinstance(n["inputs"][key], list):
                hit = self.follow(n["inputs"][key], want, through, depth + 1)
                if hit:
                    return hit
        return None

    def by_class(self, *names):
        return [n for n in self.p.values() if n["class_type"] in names]


def describe(prompt):
    g = Graph(prompt)
    out = {}
    ks = g.by_class("KSampler")
    if len(ks) != 1:
        out["check"] = f"KSampler count {len(ks)}"
        return out
    k = ks[0]["inputs"]
    for col, key in (("seed", "seed"), ("steps", "steps"), ("cfg", "cfg"), ("sampler", "sampler_name"),
                     ("scheduler", "scheduler"), ("denoise", "denoise")):
        out[col] = g.value(k.get(key))

    # model: through LoRA / switches down to the loader
    ck = g.follow(k["model"], ("CheckpointLoaderSimple",))
    un = g.follow(k["model"], ("UNETLoader",))
    if ck:
        out["model_family"], out["model_file"] = "checkpoint", ck["inputs"].get("ckpt_name")
    elif un:
        out["model_family"], out["model_file"] = "unet", un["inputs"].get("unet_name")
    lora = g.follow(k["model"], ("LoraLoaderModelOnly", "LoraLoader"))
    out["lora"] = lora["inputs"].get("lora_name") if lora else "off"
    out["lora_strength"] = lora["inputs"].get("strength_model") if lora else ""

    clip = g.by_class("CLIPLoader")
    out["text_encoder"] = clip[0]["inputs"].get("clip_name") if clip else (out.get("model_file") if ck else "")
    vae = g.by_class("VAELoader")
    out["vae"] = vae[0]["inputs"].get("vae_name") if vae else ("(in checkpoint)" if ck else "")

    # prompts
    pos = g.follow(k["positive"], ("CLIPTextEncode",))
    out["positive_prompt"] = g.value(pos["inputs"].get("text")) if pos else None
    neg_node = g.node(k["negative"])
    if neg_node and neg_node["class_type"] == "ConditioningZeroOut":
        out["negative_prompt"] = "(zeroed)"
    else:
        neg = g.follow(k["negative"], ("CLIPTextEncode",))
        out["negative_prompt"] = g.value(neg["inputs"].get("text")) if neg else None

    # prompt enhance: the switch whose true branch is TextGenerate
    out["prompt_enhance"] = "n/a"
    for s in g.by_class("ComfySwitchNode"):
        t = g.node(s["inputs"].get("on_true"))
        if t and t["class_type"] == "TextGenerate":
            out["prompt_enhance"] = "on" if g.value(s["inputs"].get("switch")) else "off"

    lat = g.by_class("EmptyLatentImage")
    out["batch_size"] = g.value(lat[0]["inputs"].get("batch_size")) if lat else None
    rs = g.by_class("ResolutionSelector")
    if rs:
        out["res_aspect"] = rs[0]["inputs"].get("aspect_ratio")
        out["res_megapixels"] = rs[0]["inputs"].get("megapixels")
    return out


def row_for(report, run, path):
    m = NAME_RE.match(path.name)
    row = {c: "" for c in COLUMNS}
    row.update(report=report, run=run, file=path.name)
    if m:
        if m["p"] is not None:
            row.update(kind="measure", prompt_idx=int(m["p"]), seed_in_name=int(m["s"]))
        else:
            row["kind"] = m["other"]               # warmup, batch4, ...
        row["image_no"] = int(m["n"])
    data = path.read_bytes()
    row["file_bytes"] = len(data)
    row["file_sha256"] = hashlib.sha256(data).hexdigest()
    with Image.open(path) as im:
        info = dict(im.info)
        rgb = im.convert("RGB")
        row["width"], row["height"] = rgb.size
        h = hashlib.sha256(f"{rgb.size[0]}x{rgb.size[1]}:".encode())
        h.update(rgb.tobytes())
        row["pixel_sha256"] = h.hexdigest()
    checks = []
    if "prompt" not in info:
        checks.append("no workflow in PNG")
    else:
        d = describe(json.loads(info["prompt"]))
        if d.get("check"):
            checks.append(d.pop("check"))
        row.update({k: ("" if v is None else v) for k, v in d.items()})
    if row["seed_in_name"] != "" and row["seed"] != "" and int(row["seed"]) != row["seed_in_name"]:
        checks.append("seed differs from file name")
    row["check"] = "; ".join(checks) or "ok"
    return row


def runs_of(report):
    rdir = RESULTS / report
    runs = []
    for sub in sorted(p for p in rdir.iterdir() if p.is_dir()):
        for env in sub.glob("*_env.json"):
            runs.append(env.name[: -len("_env.json")])
    return runs


def build(report):
    rows = []
    for run in runs_of(report):
        folder = IMG / run
        if not folder.is_dir():
            print(f"  ! {report}: image folder not found: {folder}")
            continue
        files = sorted(folder.glob("*.png"))
        for f in files:
            rows.append(row_for(report, run, f))
        print(f"  {report} / {run}: {len(files)} images")
    out = RESULTS / report / "image_manifest.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if r["check"] != "ok"]
    print(f"  -> {out.relative_to(HERE)} ({len(rows)} rows, {len(bad)} with notes)")
    return rows


def rebuild_all():
    rows = []
    for f in sorted(RESULTS.glob("Report */image_manifest.csv")):
        with open(f, encoding="utf-8") as fh:
            rows += list(csv.DictReader(fh))
    out = RESULTS / "image_manifest_all.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"-> {out.relative_to(HERE)} ({len(rows)} rows)")


def main(argv):
    print(f"frostlab_manifest {VERSION}, images from {IMG}")
    if argv == ["--all"]:
        reports = sorted(p.name for p in RESULTS.glob("Report *") if p.is_dir())
    elif argv:
        reports = argv
    else:
        print(__doc__)
        return 1
    for r in reports:
        if not (RESULTS / r).is_dir():
            print(f"  ! no folder {RESULTS / r}")
            return 1
        build(r)
    rebuild_all()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
