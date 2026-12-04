"""Build English versions of Dr. Mog's tutorial cards.

The game shows an illustrated card with each feature tutorial
(/dff/static/lang/image/func_tutorial/<key>/pic_<n>.png). This repository holds no game art
(RULES.md 1), only a spec per card: where the Japanese text sits and what English goes there.
This script downloads the original cards from the game's public image server, erases the
Japanese and draws the English, all on your own machine:

  python cards/build_cards.py              # fetch what's missing, render every spec, install
  python cards/build_cards.py job_1 ...    # only these cards
  python cards/build_cards.py --no-fetch   # use originals already downloaded

Folders (all gitignored, under local/):
  local/cards/src/<key>_<n>.png      originals as downloaded
  local/cards/en/<key>_<n>.png       English renders, full quality
  local/images/func_tutorial/<key>/pic_<n>.png   what the proxy serves (its default primer_images)

Spec (cards/specs/<key>_<n>.json):
  {"source": "<key>_<n>.png",
   "boxes": [{"box": [x0, y0, x1, y1],         # area holding Japanese text, erased first
              "text": "English\\nsecond line",
              "style": "body",                  # preset in STYLES
              "align": "center|left",           # optional
              "erase": true,                    # true = inpaint the box, false = draw over,
                                                # "flat" = fill (with "color" or the box's median),
                                                # "text" = only letter pixels (see "keys", "dark")
              "clear": false,                   # make the box transparent (text on transparent cards)
              "pad": 4,                         # extra erase margin for erase=true
              "textbox": [x0, y0, x1, y1],      # optional: draw here instead of in "box"
              "size": 30, "fill": [r, g, b]}]}  # optional overrides
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import urllib.request

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SPECS = os.path.join(HERE, "specs")
LOCAL = os.path.join(REPO, "local")
BASE = "https://dff.sp.mbga.jp/dff/static/lang/image/"


def image_path(name):
    """Where a spec's image lives under /dff/static/lang/image/: the spec's own "path" (any game image,
    e.g. event_intro/extreme/item_05.png), or a tutorial card func_tutorial/<key>/pic_<n>.png by name."""
    try:
        p = json.load(open(os.path.join(SPECS, name + ".json"), encoding="utf-8")).get("path")
    except OSError:
        p = None
    if p:
        return p
    key, n = name.rsplit("_", 1)
    return f"func_tutorial/{key}/pic_{n}.png"


def find_font(*paths):
    for p in paths:
        if os.path.exists(p):
            return p
    sys.exit("No suitable bold font found; install Segoe UI (Windows), Arial Black or DejaVu Sans.")


FONT_BLACK = find_font("C:/Windows/Fonts/seguibl.ttf", "C:/Windows/Fonts/ariblk.ttf",
                       "/Library/Fonts/Arial Black.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf",
                       "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT_BOLD = find_font("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
                      "/Library/Fonts/Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")

STYLES = {  # font, max size, fill, stroke width, stroke colour
    "header": (FONT_BLACK, 30, (255, 255, 255), 4, (32, 64, 140)),
    "title": (FONT_BLACK, 44, (230, 30, 40), 5, (255, 255, 255)),
    "body": (FONT_BOLD, 26, (255, 255, 255), 0, (0, 0, 0)),
    "label": (FONT_BLACK, 26, (110, 200, 255), 3, (20, 40, 80)),
    "big": (FONT_BLACK, 62, (255, 240, 40), 5, (30, 30, 30)),
    "bubble": (FONT_BOLD, 20, (30, 60, 140), 0, (0, 0, 0)),
    "band": (FONT_BLACK, 34, (255, 255, 255), 3, (60, 40, 40)),
    "caption": (FONT_BLACK, 30, (255, 255, 255), 4, (40, 80, 170)),
    "yellow": (FONT_BLACK, 30, (255, 228, 60), 4, (35, 25, 10)),
    "red": (FONT_BLACK, 28, (225, 30, 40), 3, (255, 255, 255)),
    "float": (FONT_BOLD, 18, (30, 60, 150), 2, (255, 255, 255)),   # bubble text with no bubble (transparent cards)
    "green": (FONT_BLACK, 22, (110, 230, 110), 0, (0, 0, 0)),
    "pink": (FONT_BLACK, 22, (245, 110, 110), 0, (0, 0, 0)),
    "greenbig": (FONT_BLACK, 34, (120, 235, 110), 4, (20, 50, 20)),
}


def erase(img, alpha, boxes):
    """Remove the Japanese from the boxes. Colour and alpha are repainted with the same mask, so
    letters drawn over transparency or semi-transparent panels leave no letter-shaped opacity."""
    mask = np.zeros(img.shape[:2], np.uint8)
    for b in boxes:
        x0, y0, x1, y1 = b["box"]
        if b.get("erase") == "flat":  # flat backgrounds (speech bubbles, panels)
            c = b.get("color")
            img[y0:y1, x0:x1] = np.array(c[::-1] if c else np.median(img[y0:y1, x0:x1].reshape(-1, 3), axis=0), dtype=np.uint8)
            alpha[y0:y1, x0:x1] = int(np.median(alpha[y0:y1, x0:x1]))
            continue
        if b.get("erase") == "text":  # only letter pixels, chosen by colour; keeps bands and art behind
            reg = img[y0:y1, x0:x1].astype(int)  # BGR
            mn, mx = reg.min(axis=2), reg.max(axis=2)
            pick = {
                "white": mn > 185,
                "yellow": (reg[..., 2] > 200) & (reg[..., 1] > 170) & (reg[..., 0] < 170),
                "dark": mx < b.get("dark", 75),  # outlines; lower it on dark chalkboard
                "red": (reg[..., 2] > 170) & (reg[..., 1] < 120) & (reg[..., 0] < 120),
                "blue": (reg[..., 0] > 140) & (reg[..., 2] < 130),
                "green": (reg[..., 1] > 170) & (reg[..., 2] < 150) & (reg[..., 0] < 170),
                "orange": (reg[..., 2] > 200) & (reg[..., 1] > 90) & (reg[..., 1] < 200) & (reg[..., 0] < 110),
                "ink": (reg[..., 0] > reg[..., 2] + 30) & (mx < 210),  # dark-blue lettering in speech bubbles
                "pink": (reg[..., 2] > 200) & (reg[..., 0] > 140) & (reg[..., 1] < 160),
            }
            m = (np.any([pick[k] for k in b.get("keys", ["white", "yellow", "dark"])], axis=0) * 255).astype(np.uint8)
            mask[y0:y1, x0:x1] = np.maximum(mask[y0:y1, x0:x1], cv2.dilate(m, np.ones((5, 5), np.uint8)))
            continue
        if b.get("erase", True):
            p = b.get("pad", 4)
            mask[max(0, y0 - p):y1 + p, max(0, x0 - p):x1 + p] = 255
    if not mask.any():
        return img, alpha
    return cv2.inpaint(img, mask, 7, cv2.INPAINT_TELEA), cv2.inpaint(alpha, mask, 7, cv2.INPAINT_TELEA)


def fit_font(draw, text, path, size, stroke, w, h):
    while size > 8:
        f = ImageFont.truetype(path, size)
        x0, y0, x1, y1 = draw.multiline_textbbox((0, 0), text, font=f, stroke_width=stroke, spacing=2, align="center")
        if x1 - x0 <= w and y1 - y0 <= h:
            return f, (x0, y0, x1, y1)
        size -= 1
    f = ImageFont.truetype(path, 8)
    return f, draw.multiline_textbbox((0, 0), text, font=f, stroke_width=stroke)


def render(name, src_dir, out_dir):
    spec = json.load(open(os.path.join(SPECS, name + ".json"), encoding="utf-8"))
    src = Image.open(os.path.join(src_dir, spec.get("source", name + ".png"))).convert("RGBA")
    alpha = np.array(src.getchannel("A"))
    rgb = cv2.cvtColor(np.array(src.convert("RGB")), cv2.COLOR_RGB2BGR)
    rgb, alpha = erase(rgb, alpha, spec["boxes"])
    for b in spec["boxes"]:
        if b.get("clear"):  # text straight on transparency: back to the card's background veil (~0)
            x0, y0, x1, y1 = b["box"]
            alpha[y0:y1, x0:x1] = int(np.percentile(alpha[y0:y1, x0:x1], 5))
    base = Image.fromarray(cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB)).convert("RGBA")
    base.putalpha(Image.fromarray(alpha))
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))  # English on its own layer, then on top
    d = ImageDraw.Draw(layer)
    for b in spec["boxes"]:
        if not b.get("text"):
            continue
        path, size, fill, stroke, sfill = STYLES[b.get("style", "body")]
        x0, y0, x1, y1 = b.get("textbox", b["box"])
        f, (bx0, by0, bx1, by1) = fit_font(d, b["text"], path, b.get("size", size), stroke, x1 - x0, y1 - y0)
        align = b.get("align", "center")
        x = x0 - bx0 + ((x1 - x0 - (bx1 - bx0)) / 2 if align == "center" else 0)
        y = y0 - by0 + (y1 - y0 - (by1 - by0)) / 2
        d.multiline_text((x, y), b["text"], font=f, fill=tuple(b.get("fill", fill)), stroke_width=stroke,
                         stroke_fill=tuple(b.get("stroke_fill", sfill)), spacing=2, align=align)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, name + ".png")
    Image.alpha_composite(base, layer).save(out)
    return out


def install(name, out_dir, serve_dir):
    """Copy a render to where the proxy serves it, as a small palette PNG like the originals."""
    out = os.path.join(serve_dir, *image_path(name).split("/"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.open(os.path.join(out_dir, name + ".png")).convert("RGBA").quantize(256, method=Image.Quantize.FASTOCTREE).save(out, optimize=True)
    return out


def fetch(name, src_dir):
    """Download one original card from the game's public image server, if not already here."""
    dest = os.path.join(src_dir, name + ".png")
    if os.path.exists(dest):
        return False
    req = urllib.request.Request(BASE + image_path(name), headers={"User-Agent": "Mozilla/5.0 (Linux; Android 12)"})
    data = urllib.request.urlopen(req, timeout=20).read()
    if not data.startswith(b"\x89PNG"):
        raise ValueError(f"{name}: not a PNG")
    os.makedirs(src_dir, exist_ok=True)
    open(dest, "wb").write(data)
    return True


def sheet(names, folder, scale, out):
    """Side-by-side contact sheet for checking several cards at once (grey = transparent)."""
    ims = [Image.open(os.path.join(folder, n + ".png")).convert("RGBA") for n in names]
    sh = Image.new("RGBA", (sum(i.width for i in ims), max(i.height for i in ims)), (40, 40, 40, 255))
    x = 0
    for i in ims:
        sh.alpha_composite(i, (x, 0))
        x += i.width
    sh.resize((int(sh.width * scale), int(sh.height * scale))).save(out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="cards to build (default: every spec)")
    ap.add_argument("--src", default=os.path.join(LOCAL, "cards", "src"), help="downloaded originals")
    ap.add_argument("--out", default=os.path.join(LOCAL, "cards", "en"), help="full-quality English renders")
    ap.add_argument("--serve", default=os.path.join(LOCAL, "images"), help="the proxy's primer_images folder")
    ap.add_argument("--no-fetch", action="store_true", help="don't download missing originals")
    ap.add_argument("--no-install", action="store_true", help="render only; don't copy into --serve")
    ap.add_argument("--sheet", choices=["src", "en"], help="only make a contact sheet of the named cards")
    ap.add_argument("--scale", type=float, default=0.75)
    a = ap.parse_args()
    if a.sheet:
        print(sheet(a.names, a.src if a.sheet == "src" else a.out, a.scale, os.path.join(LOCAL, "card_sheet.png")))
        return
    names = a.names or sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(SPECS, "*.json")))
    got = failed = missing = net_fails = 0
    for i, n in enumerate(names, 1):
        if i == 1 or i % 10 == 0 or i == len(names):
            print(f"[{i}/{len(names)}] {n}", flush=True)
        try:
            if not a.no_fetch:
                try:
                    got += fetch(n, a.src)
                    net_fails = 0
                except OSError as e:  # urllib's network errors are OSErrors
                    net_fails += 1
                    if net_fails >= 3 and got == 0:
                        print(f"\nCan't reach the game's image server ({e}).\nCheck your internet connection "
                              f"and run this again; cards already built are kept.", flush=True)
                        sys.exit(1)
                    raise
            if not os.path.exists(os.path.join(a.src, n + ".png")):
                missing += 1
                failed += 1
                continue
            render(n, a.src, a.out)
            if not a.no_install:
                install(n, a.out, a.serve)
        except Exception as e:  # one bad card shouldn't stop the rest
            failed += 1
            print(f"  {n}: {e}", flush=True)
    if missing:
        print(f"{missing} original{'s' if missing != 1 else ''} not downloaded yet (in {a.src})"
              + ("; run without --no-fetch to download them" if a.no_fetch else ""))
    print(f"{len(names) - failed} cards built ({got} downloaded, {failed} failed) -> {a.serve if not a.no_install else a.out}")


if __name__ == "__main__":
    main()
