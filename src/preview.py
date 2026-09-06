#!/usr/bin/env python3
"""Setzt eine realistische rEFInd-Vorschau aus den Theme-Assets zusammen.
Layout follows the current theme.conf (font, icon sizes) and the actual
pixel dimensions of the generated assets, so it works at any resolution."""
import os
import re
from PIL import Image

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_conf(directive):
    with open(os.path.join(OUT, "theme.conf")) as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            m = re.match(rf"^\s*{directive}\s+(.+?)\s*$", line)
            if m:
                return m.group(1)
    return None


def theme_path(value):
    prefix = "themes/finn-term/"
    if value.startswith(prefix):
        return os.path.join(OUT, value[len(prefix):])
    return os.path.join(OUT, value)


font_path = theme_path(read_conf("font") or "themes/finn-term/fonts/jetbrains-mono-30.png")
big_size = int(read_conf("big_icon_size") or 256)
small_size = int(read_conf("small_icon_size") or 96)

bg = Image.open(os.path.join(OUT, "background.png")).convert("RGBA")
W, H = bg.size

sel_big = Image.open(os.path.join(OUT, "selection_big.png")).convert("RGBA")
arch = Image.open(os.path.join(OUT, "icons/os_arch.png")).convert("RGBA") \
       .resize((big_size, big_size), Image.LANCZOS)
shell = Image.open(os.path.join(OUT, "icons/tool_shell.png")).convert("RGBA") \
        .resize((small_size, small_size), Image.LANCZOS)
shutdown = Image.open(os.path.join(OUT, "icons/func_shutdown.png")).convert("RGBA") \
           .resize((small_size, small_size), Image.LANCZOS)
reset = Image.open(os.path.join(OUT, "icons/func_reset.png")).convert("RGBA") \
        .resize((small_size, small_size), Image.LANCZOS)

# rEFInd-Layout: großes Icon mittig, Selection drumherum
sc = sel_big.width / 288.0
cx, cy = W // 2, int(H * 0.48)
bg.alpha_composite(sel_big, (cx - sel_big.width // 2, cy - sel_big.height // 2))
bg.alpha_composite(arch, (cx - arch.width // 2, cy - arch.height // 2))

# kleine Tool-Reihe darunter
ty = cy + int(190 * sc)
gap = int(150 * sc)
for i, ic in enumerate([shell, reset, shutdown]):
    bg.alpha_composite(ic, (cx - gap - ic.width // 2 + i * gap, ty))

# Menütext aus dem generierten rEFInd-Font rendern (so sieht's wirklich aus)
fontimg = Image.open(font_path).convert("RGBA")
cell = fontimg.width // 96


def draw_string(dst, s, cx_center, y):
    x = cx_center - len(s) * cell // 2
    for ch in s:
        idx = ord(ch) - 32
        if not (0 <= idx < 95):
            idx = 95
        g = fontimg.crop((idx * cell, 0, (idx + 1) * cell, fontimg.height))
        dst.alpha_composite(g, (x, y))
        x += cell


draw_string(bg, "Boot Arch Linux from FAEARCH", W // 2, ty + int(130 * sc))
draw_string(bg, "Use arrow keys to move cursor; Enter to boot;", W // 2, H - int(130 * sc))
draw_string(bg, "Insert, Tab, or F2 for more options; Esc or Backspace to refresh", W // 2, H - int(90 * sc))

bg.convert("RGB").save(os.path.join(OUT, "PREVIEW.png"))
print("PREVIEW.png ok")
