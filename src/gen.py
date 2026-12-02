#!/usr/bin/env python3
"""Generiert das finn-term rEFInd-Theme: Terminal-Style in Schwarz/Lila/Pink.
Regenerates background.png, selection_*.png and the font bitmap into the repo
root and keeps theme.conf's resolution/icon/font settings in sync.

Usage:
    python src/gen.py              # defaults to 2560x1440
    python src/gen.py 1920 1080    # your display's native resolution
    python src/gen.py 1920         # height derived as 16:9
"""
import argparse
import glob
import os
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ======================================================================
#  CONFIG: edit this block, then run  python src/gen.py
# ======================================================================
DEFAULT_WIDTH  = 2560            # design/native resolution (16:9)
DEFAULT_HEIGHT = 1440

FONT_PATH = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"
FONT_BOLD = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Bold.ttf"
# if those don't exist, fc-match and common font dirs are tried automatically

HOSTNAME = "faearch"            # shown pink in the top-left header

# fake boot log: (name, value, status), put your own hardware here
BOOT_ROWS = [
    ("cpu    ", "AMD RYZEN 7 9850X3D ", "[ ONLINE ]"),
    ("gpu    ", "RADEON RX 9070 XT ", "[ ONLINE ]"),
    ("memory ", "32768M DDR5 @ 5600MT/S ", "[ OK ]"),
    ("disk   ", "SAMSUNG 990 PRO 2TB ", "[ MOUNTED ]"),
]

# the last line of the boot log comes in two flavours. background.png gets
# the first one, background-windows.png the second (for dual booters,
# install with  sudo ./install.sh --windows)
WINDOWS_GONE = ("windows", "", "[ NOT FOUND ] :3")
WINDOWS_BACK = ("windows", "TINY11 (LOL ONLY) ", "[ TOLERATED ] :/")

# Palette
BG      = (7, 4, 15)        # tiefschwarz mit Lila-Stich
PURPLE  = (167, 139, 250)   # Haupt-Lila (Text)
PURPLE_D= (109, 82, 190)    # dunkleres Lila (dots/divider)
DIM     = (74, 60, 120)     # gedimmt
PINK    = (244, 114, 182)   # Akzent-Pink
PINK_HI = (255, 158, 210)   # helles Pink

# resolution-independent reference sizes the layout is designed around
DESIGN_W, DESIGN_H = 2560, 1440
# ======================================================================

W, H = DEFAULT_WIDTH, DEFAULT_HEIGHT
SCALE = 1.0


def S(px):
    """Scale a design-dimension pixel value to the target resolution (half-up)."""
    return int(px * SCALE + 0.5)


def resolve_font(bold=False):
    """Return a usable JetBrains Mono Nerd Font path, or exit with a hint."""
    configured = FONT_BOLD if bold else FONT_PATH
    if os.path.isfile(configured):
        return configured
    family = "JetBrainsMono Nerd Font:style=Bold" if bold else "JetBrainsMono Nerd Font"
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", family],
                             capture_output=True, text=True).stdout.strip()
        if out and os.path.isfile(out):
            return out
    except FileNotFoundError:
        pass
    for root in ("/usr/share/fonts", os.path.expanduser("~/.local/share/fonts")):
        pat = "*JetBrainsMonoNerd*[Bb]old*" if bold else "*JetBrainsMonoNerd*[Rr]egular*"
        for f in glob.glob(os.path.join(root, "**", pat), recursive=True):
            if os.path.isfile(f):
                return f
    raise SystemExit(
        "JetBrains Mono Nerd Font not found. Install it (e.g. 'pacman -S "
        "ttf-jetbrains-mono-nerd') or set FONT_PATH/FONT_BOLD in src/gen.py")


def scanlines(img, period=4, strength=70):
    """Dunkelt jede period-te Zeile ab (CRT-Look)."""
    px = img.load()
    for y in range(0, img.height, period):
        for x in range(img.width):
            p = px[x, y]
            if len(p) == 4:
                r, g, b, a = p
                px[x, y] = (r * (255 - strength) // 255,
                            g * (255 - strength) // 255,
                            b * (255 - strength) // 255, a)
            else:
                r, g, b = p
                px[x, y] = (r * (255 - strength) // 255,
                            g * (255 - strength) // 255,
                            b * (255 - strength) // 255)
    return img


# ---------------------------------------------------------------- background
def make_background(rows, name="background.png"):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # sehr subtiler radialer Glow hinter der Icon-Zone (Mitte)
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    rw, rh = S(700), S(420)
    gd.ellipse([W//2 - rw, H//2 - rh, W//2 + rw, H//2 + rh], fill=26)
    glow = glow.filter(ImageFilter.GaussianBlur(S(180)))
    tint = Image.new("RGB", (W, H), (60, 36, 110))
    img = Image.composite(tint, img, glow.point(lambda v: v))
    img = Image.blend(Image.new("RGB", (W, H), BG), img, 0.9)

    # Text-Layer (fürs Glühen separat)
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    f_hdr = ImageFont.truetype(resolve_font(bold=True), S(34))
    f     = ImageFont.truetype(resolve_font(bold=False), S(26))

    x0, y = S(90), S(70)
    lh = S(44)

    td.text((x0, y), HOSTNAME, font=f_hdr, fill=PINK_HI)
    wpx = td.textlength(HOSTNAME, font=f_hdr)
    td.text((x0 + wpx, y), " // boot sequence", font=f_hdr, fill=PURPLE)
    y += int(lh * 1.35)
    td.text((x0, y), "─" * 52, font=f, fill=PURPLE_D)
    y += lh

    dots_end_px = S(1050)  # rechte Kante der Punktreihe
    for label, val, status in rows:
        td.text((x0, y), "> ", font=f, fill=PINK)
        x = x0 + td.textlength("> ", font=f)
        td.text((x, y), label + " :: ", font=f, fill=DIM)
        x += td.textlength(label + " :: ", font=f)
        td.text((x, y), val, font=f, fill=PURPLE)
        x += td.textlength(val, font=f)
        ndots = max(2, int((dots_end_px - x) // td.textlength(".", font=f)))
        td.text((x, y), "." * ndots + " ", font=f, fill=PURPLE_D)
        x += td.textlength("." * ndots + " ", font=f)
        td.text((x, y), status, font=f, fill=PINK if any(k in status for k in ("NOT FOUND", "ONLINE", "TOLERATED")) else PURPLE)
        y += lh

    y += int(lh * 0.6)
    td.text((x0, y), "> awaiting boot target ...", font=f, fill=PURPLE)
    y += lh
    td.text((x0, y), "> ", font=f, fill=PINK)
    cx = x0 + td.textlength("> ", font=f)
    td.rectangle([cx, y + S(4), cx + S(16), y + S(32)], fill=PINK)  # Block-Cursor

    # Glow unter den Text legen
    glow_txt = txt.filter(ImageFilter.GaussianBlur(6))
    img = img.convert("RGBA")
    img.alpha_composite(glow_txt)
    img.alpha_composite(glow_txt)  # doppelt = kräftigeres Glühen
    img.alpha_composite(txt)
    img = img.convert("RGB")

    scanlines(img, period=4, strength=60)

    # Vignette
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.rectangle([0, 0, W, H], fill=64)
    oo, ov = S(300), S(200)
    vd.ellipse([-oo, -ov, W + oo, H + ov], fill=0)
    vig = vig.filter(ImageFilter.GaussianBlur(S(250)))
    img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, vig)

    img.save(os.path.join(OUT, name))
    print(name, "ok")


# ---------------------------------------------------------------- selection
def make_selection(size, pad, name, lw=3):
    """Terminal-Eckklammern in Pink mit Glow + Scanline-Aussparung."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = pad          # Abstand vom Rand
    ln = size // 5   # Länge der Eck-Arme
    col = PINK + (255,)
    for (x, y, dx, dy) in [(c, c, 1, 1), (size - c, c, -1, 1),
                           (c, size - c, 1, -1), (size - c, size - c, -1, -1)]:
        d.line([x, y, x + dx * ln, y], fill=col, width=lw)
        d.line([x, y, x, y + dy * ln], fill=col, width=lw)
    glow = img.filter(ImageFilter.GaussianBlur(5))
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(glow)
    out.alpha_composite(img)
    scanlines(out, period=4, strength=90)
    out.save(os.path.join(OUT, name))
    print(name, "ok")


# ---------------------------------------------------------------- font
def make_font(size=30, name=None):
    """rEFInd-Font: 96 Zellen (ASCII 32-126 + Fallback '?') in einer Reihe."""
    f = ImageFont.truetype(resolve_font(bold=False), size)
    cell = int(round(f.getlength("M")))
    h = size + 6
    img = Image.new("RGBA", (cell * 96, h), (0, 0, 0, 0))
    fdir = os.path.join(OUT, "fonts")
    fname = name or f"jetbrains-mono-{size}.png"
    for old in glob.glob(os.path.join(fdir, "jetbrains-mono-*.png")):
        if os.path.basename(old) != fname:
            os.remove(old)
    d = ImageDraw.Draw(img)
    asc, desc = f.getmetrics()
    ybase = (h - (asc + desc)) // 2
    lavender = (196, 181, 253, 255)  # helles Lavendel für gute Lesbarkeit
    for i in range(95):
        ch = chr(32 + i)
        wpx = f.getlength(ch)
        d.text((i * cell + (cell - wpx) / 2, ybase), ch, font=f, fill=lavender)
    d.text((95 * cell + (cell - f.getlength("?")) / 2, ybase), "?", font=f, fill=lavender)
    img.save(os.path.join(fdir, fname))
    print(fname, f"ok ({cell*96}x{h}, cell {cell}px)")
    return fname


# ---------------------------------------------------------------- theme.conf
def update_conf(big_size, small_size, font_name):
    """Keep theme.conf's resolution/icon/font lines in sync with the output."""
    conf = os.path.join(OUT, "theme.conf")
    with open(conf) as fh:
        text = fh.read()

    def sub(directive, value):
        nonlocal text
        pat = re.compile(rf"^[ \t]*{directive}[ \t]+[^\n]*$", re.MULTILINE)
        if pat.search(text):
            text = pat.sub(f"{directive} {value}", text, count=1)
        else:
            text += f"\n{directive} {value}\n"

    # "max" instead of W x H: a fixed mode the firmware doesn't have makes
    # rEFInd stop with "Error setting graphics mode" before the menu
    sub("resolution", "max")
    sub("big_icon_size", str(big_size))
    sub("small_icon_size", str(small_size))
    sub("font", f"themes/finn-term/fonts/{font_name}")

    with open(conf, "w") as fh:
        fh.write(text)


# ---------------------------------------------------------------- main
def main():
    global W, H, SCALE, FONT_PATH, FONT_BOLD
    ap = argparse.ArgumentParser(
        description="Generate the finn-term rEFInd theme assets at a given resolution.")
    ap.add_argument("width", nargs="?", type=int, default=DEFAULT_WIDTH,
                    help=f"display width in px (default {DEFAULT_WIDTH})")
    ap.add_argument("height", nargs="?", type=int, default=None,
                    help="display height in px (default: 16:9 derived from width)")
    args = ap.parse_args()

    W = args.width
    H = args.height or round(W * 9 / 16)
    SCALE = min(W / DESIGN_W, H / DESIGN_H)
    FONT_PATH = resolve_font(bold=False)
    FONT_BOLD = resolve_font(bold=True)

    print(f"finn-term @ {W}x{H} (scale {SCALE:.3f}, font {FONT_PATH})")
    os.makedirs(os.path.join(OUT, "fonts"), exist_ok=True)

    make_background(BOOT_ROWS + [WINDOWS_GONE])
    make_background(BOOT_ROWS + [WINDOWS_BACK], "background-windows.png")
    make_selection(S(288), S(10), "selection_big.png", lw=S(4))
    make_selection(S(128), S(6), "selection_small.png", lw=S(3))
    font_name = make_font(S(30))
    update_conf(S(256), S(96), font_name)
    print("theme.conf synced (resolution, icon sizes, font)")


if __name__ == "__main__":
    main()
