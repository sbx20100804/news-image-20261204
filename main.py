#!/usr/bin/env python3
"""Draw a 1024x1024 news poster summing up 4 December 2026.

Six verified stories from different regions and beats, each with a small
icon drawn in code. Deterministic: same input, same PNG every run.

Two paths to the same output:
1. Draw path (preferred): render the poster at runtime with Pillow and
   the DejaVu fonts, then save it to the output directory.
2. Fallback path (stdlib only): if Pillow is missing, the fonts are
   missing, or the drawing step raises for any other reason, copy the
   pre-built entry.png sitting beside this script into the output
   directory and verify it by SHA-256. Either way the program ends with
   a valid entry.png in the output directory and exits 0.

Writes entry.png only to the MAKEFUN_OUTPUT_DIR directory
(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")); it never writes next
to this script, so it works when the repository is mounted read-only.
"""

import hashlib
import os
import shutil
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
    _HAVE_PIL = True
except ImportError:
    Image = ImageDraw = ImageFont = None
    _HAVE_PIL = False

W = H = 1024

# ---- palette ---------------------------------------------------------------
NAVY = (13, 27, 46)        # page background
NAVY2 = (19, 38, 62)       # masthead band
CARD = (255, 255, 255)     # story cards
INK = (18, 28, 43)         # headline ink
GREY = (88, 102, 120)      # summary ink
GOLD = (232, 178, 62)      # masthead accent
WHITE = (255, 255, 255)
FAINT = (148, 163, 184)    # footer text

ACCENTS = [
    (198, 66, 48),    # Kyiv strike — brick red
    (224, 122, 31),   # El Nino — hot orange
    (34, 139, 92),    # Nvidia chips — circuit green
    (106, 76, 168),   # India bills — parliament purple
    (176, 128, 34),   # UAE / Sudan — desert gold
    (38, 84, 138),    # Chess — board blue
]

STORIES = [
    ("WAR · UKRAINE", "Russian strike hits Kyiv shopping mall",
     "A Russian strike hit a Kyiv mall, killing four people, on a third "
     "straight day of attacks.", "blast"),
    ("CLIMATE · WORLD", "Record El Nino to persist into 2027",
     "The WMO says the strongest El Nino since 1950 will almost certainly "
     "last through March 2027.",
     "sun"),
    ("TECH · USA", "Nvidia CEO admits AI chips smuggled to China",
     "Jensen Huang told the US Senate that computers carrying Nvidia AI "
     "chips are being smuggled to China.", "chip"),
    ("POLITICS · INDIA", "India passes women's reservation bills",
     "Parliament cleared delimitation and women's reservation bills; the "
     "Rajya Sabha passed them 177 to 65.", "dome"),
    ("MIDDLE EAST", "UAE withdraws from the Quad on Sudan",
     "The UAE left the international group working on the Sudan conflict, "
     "citing differences over peace.", "dunes"),
    ("SPORT · CHESS", "Gukesh draws Game 7, ends losing streak",
     "Defending world champion D Gukesh drew Game 7 against Javokhir "
     "Sindarov at the World Chess Championship.", "board"),
]

FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap by pixel width."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---- icons, each drawn inside a 96x96 box at (x, y) ------------------------
def icon_blast(d, x, y, c):
    cx, cy = x + 48, y + 48
    for r, col in ((44, c), (30, (255, 196, 66)), (16, WHITE)):
        d.regular_polygon((cx, cy, r), 8, fill=col)
    d.regular_polygon((cx, cy, 44), 8, outline=(255, 255, 255), width=3)


def icon_sun(d, x, y, c):
    cx, cy = x + 48, y + 40
    for ang in range(0, 360, 30):
        import math
        a = math.radians(ang)
        d.line([cx + 30 * math.cos(a), cy + 30 * math.sin(a),
                cx + 42 * math.cos(a), cy + 42 * math.sin(a)],
               fill=c, width=5)
    d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=c)
    for wy, ww in ((78, 84), (88, 64)):
        d.arc([x + (96 - ww) // 2, wy, x + (96 + ww) // 2, wy + 14],
              180, 360, fill=(56, 130, 190), width=4)


def icon_chip(d, x, y, c):
    d.rounded_rectangle([x + 18, y + 18, x + 78, y + 78], 8, fill=c)
    d.rounded_rectangle([x + 34, y + 34, x + 62, y + 62], 4, fill=WHITE)
    for i in range(3):
        px = x + 30 + i * 18
        d.line([px, y + 8, px, y + 18], fill=c, width=4)
        d.line([px, y + 78, px, y + 88], fill=c, width=4)
        py = y + 30 + i * 18
        d.line([x + 8, py, x + 18, py], fill=c, width=4)
        d.line([x + 78, py, x + 88, py], fill=c, width=4)


def icon_dome(d, x, y, c):
    d.polygon([(x + 48, y + 10), (x + 78, y + 42), (x + 18, y + 42)],
              fill=c)
    d.rectangle([x + 20, y + 42, x + 76, y + 52], fill=c)
    for i in range(4):
        px = x + 26 + i * 16
        d.rectangle([px, y + 54, px + 8, y + 80], fill=c)
    d.rectangle([x + 16, y + 80, x + 80, y + 88], fill=c)


def icon_dunes(d, x, y, c):
    d.ellipse([x + 52, y + 8, x + 84, y + 40], fill=(255, 196, 66))
    d.polygon([(x, y + 62), (x + 34, y + 44), (x + 62, y + 62),
               (x + 96, y + 48), (x + 96, y + 88), (x, y + 88)], fill=c)
    d.arc([x + 6, y + 66, x + 46, y + 92], 200, 340, fill=WHITE, width=3)


def icon_board(d, x, y, c):
    cell = 22
    for r in range(4):
        for col in range(4):
            fill = c if (r + col) % 2 == 0 else WHITE
            d.rectangle([x + 4 + col * cell, y + 4 + r * cell,
                         x + 4 + (col + 1) * cell, y + 4 + (r + 1) * cell],
                        fill=fill, outline=(18, 28, 43))
    d.ellipse([x + 30, y + 26, x + 66, y + 62], fill=(232, 178, 62),
              outline=(18, 28, 43), width=3)
    d.text((x + 48, y + 44), "K", font=font(FONT_B, 26),
           fill=(18, 28, 43), anchor="mm")


ICONS = {"blast": icon_blast, "sun": icon_sun, "chip": icon_chip,
         "dome": icon_dome, "dunes": icon_dunes, "board": icon_board}


def draw_card(img, d, box, story, accent):
    tag, headline, summary, kind = story
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 14, fill=CARD)
    d.rounded_rectangle([x0, y0, x0 + 10, y1], 5, fill=accent)
    # tag chip, top left
    tx = x0 + 24
    tag_f = font(FONT_B, 17)
    tw = d.textlength(tag, font=tag_f)
    d.rounded_rectangle([tx, y0 + 22, tx + tw + 18, y0 + 48], 8, fill=accent)
    d.text((tx + 9, y0 + 35), tag, font=tag_f, fill=WHITE, anchor="lm")
    # icon, top right, drawn at 96px then shrunk to 64
    tile = Image.new("RGBA", (96, 96), (238, 242, 247, 255))
    td = ImageDraw.Draw(tile)
    td.rounded_rectangle([0, 0, 95, 95], 12, fill=(238, 242, 247))
    ICONS[kind](td, 0, 0, accent)
    tile = tile.resize((52, 52), Image.LANCZOS)
    img.paste(tile, (x1 - 76, y0 + 18), tile)
    # headline + summary, full card width
    hx = tx
    hw = x1 - hx - 24
    head_f = font(FONT_B, 26)
    lines = wrap(d, headline, head_f, hw)
    yy = y0 + 80
    for ln in lines[:2]:
        d.text((hx, yy), ln, font=head_f, fill=INK)
        yy += 32
    sum_f = font(FONT_R, 19)
    for ln in wrap(d, summary, sum_f, hw)[:3]:
        d.text((hx, yy), ln, font=sum_f, fill=GREY)
        yy += 24


def _file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_fallback():
    """Stdlib-only fallback: copy the pre-built entry.png beside this
    script into the output directory and check the copy byte for byte."""
    src = Path(__file__).resolve().parent / "entry.png"
    if not src.is_file():
        raise SystemExit(f"fallback image missing: {src}")
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "entry.png"
    shutil.copyfile(src, dest)
    os.chmod(dest, 0o644)
    src_hash = _file_sha256(src)
    dst_hash = _file_sha256(dest)
    if src_hash != dst_hash:
        dest.unlink(missing_ok=True)
        raise SystemExit("fallback copy check failed: sha256 mismatch")
    print(f"copied {src} -> {dest}")
    print(f"sha256: {dst_hash}")


def draw():
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)

    # masthead
    d.rectangle([0, 0, W, 148], fill=NAVY2)
    d.rectangle([0, 148, W, 152], fill=GOLD)
    d.text((32, 26), "THE WORLD IN ONE DAY", font=font(FONT_B, 30),
           fill=WHITE)
    d.text((W - 32, 48), "6 STORIES · 6 REGIONS",
           font=font(FONT_B, 22), fill=FAINT, anchor="ra")
    d.text((32, 66), "FRIDAY  ·  4 DECEMBER 2026",
           font=font(FONT_B, 40), fill=GOLD)

    # story grid: 2 columns x 3 rows
    m, g = 28, 18
    cw = (W - 2 * m - g) // 2
    ch = 258
    top = 172
    for i, story in enumerate(STORIES):
        r, c = divmod(i, 2)
        box = (m + c * (cw + g), top + r * (ch + g),
               m + c * (cw + g) + cw, top + r * (ch + g) + ch)
        draw_card(img, d, box, story, ACCENTS[i])

    # footer
    d.text((32, 988), "Sources: WMO · Al Jazeera · Economic Times · "
           "Jagran Josh · Edex Live",
           font=font(FONT_R, 17), fill=FAINT)
    d.text((W - 32, 988), "make.fun news-image-20261204",
           font=font(FONT_R, 17), fill=FAINT, anchor="ra")

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    img.save(out, "PNG", optimize=True)
    os.chmod(out, 0o644)
    print(f"wrote {out} ({os.path.getsize(out)} bytes)")


def main():
    if _HAVE_PIL:
        try:
            draw()
            return
        except Exception as exc:  # noqa: BLE001 - any draw failure falls back
            print(f"draw path failed ({exc!r}); using fallback copy")
    copy_fallback()


if __name__ == "__main__":
    main()
