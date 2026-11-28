#!/usr/bin/env python3
"""Melody in Frame - Show Your SYMPHONY Prelude Notes.

Pure Python 3 standard library only. Renders a framed "Your Melody"
presentation (1024x1024 PNG) for the SYMPHONY Prelude: eight melody notes
on a treble staff, each labelled with its solfege name and frequency, plus
the Melody No. (Prelude Pass number) in a gold-framed badge.

Melody (C-major arpeggio figure): C4 E4 G4 C5 E5 D5 C5 G4
Melody No.: 0427

Deterministic: same bytes on every run. No network, no third-party code.
Writes to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""

import os
import struct
import zlib

W = 1024
H = 1024

NAVY_TOP = (16, 28, 78)
NAVY_BOT = (7, 13, 36)
BAND = (15, 30, 84)
GOLD = (212, 175, 55)
GOLD_DIM = (150, 120, 38)
CREAM = (245, 239, 224)
WHITE = (255, 255, 255)
SOFT = (176, 190, 220)

# ---------------------------------------------------------------- font -----
# 5x7 bitmap font, '#' = on. Only the glyphs this picture needs.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "Y": ("10001", "10001", "10001", "01010", "00100", "00100", "00100"),
    "0": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
}

# ------------------------------------------------------------- canvas ------
px = bytearray(W * H * 3)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = color


def fill_rect(x0, y0, x1, y1, color):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W - 1, x1)
    y1 = min(H - 1, y1)
    for y in range(y0, y1 + 1):
        base = (y * W + x0) * 3
        for x in range(x0, x1 + 1):
            px[base], px[base + 1], px[base + 2] = color
            base += 3


def hline(x0, x1, y, color, thick=1):
    for t in range(thick):
        for x in range(x0, x1 + 1):
            set_px(x, y + t, color)


def vline(x, y0, y1, color, thick=1):
    for t in range(thick):
        for y in range(y0, y1 + 1):
            set_px(x + t, y, color)


def line(x0, y0, x1, y1, color, thick=1):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        for tx in range(thick):
            for ty in range(thick):
                set_px(x + tx, y + ty, color)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


def fill_ellipse(cx, cy, rx, ry, color):
    for dy in range(-ry, ry + 1):
        w = int(rx * (1 - (dy / ry) ** 2) ** 0.5)
        for dx in range(-w, w + 1):
            set_px(cx + dx, cy + dy, color)


def ellipse_outline(cx, cy, rx, ry, color, thick=2):
    for t in range(thick):
        for deg in range(0, 360):
            import math
            a = math.radians(deg)
            set_px(int(cx + (rx - t) * math.cos(a)),
                   int(cy + (ry - t) * math.sin(a)), color)


def diamond(cx, cy, r, color):
    line(cx, cy - r, cx + r, cy, color, 2)
    line(cx + r, cy, cx, cy + r, color, 2)
    line(cx, cy + r, cx - r, cy, color, 2)
    line(cx - r, cy, cx, cy - r, color, 2)


def arc(cx, cy, rx, ry, a0, a1, color):
    import math
    for deg in range(a0, a1 + 1):
        a = math.radians(deg)
        set_px(int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)), color)


def round_rect(x0, y0, x1, y1, r, color, thick=3, fill=None):
    if fill is not None:
        fill_rect(x0 + r, y0, x1 - r, y1, fill)
        fill_rect(x0, y0 + r, x1, y1 - r, fill)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            fill_ellipse(cx, cy, r, r, fill)
    for t in range(thick):
        hline(x0 + r, x1 - r, y0 + t, color)
        hline(x0 + r, x1 - r, y1 - t, color)
        vline(x0 + t, y0 + r, y1 - r, color)
        vline(x1 - t, y0 + r, y1 - r, color)
        rr = r - t
        arc(x1 - r, y0 + r, rr, rr, 270, 360, color)  # top right
        arc(x0 + r, y0 + r, rr, rr, 180, 270, color)  # top left
        arc(x0 + r, y1 - r, rr, rr, 90, 180, color)   # bottom left
        arc(x1 - r, y1 - r, rr, rr, 0, 90, color)     # bottom right


# -------------------------------------------------------------- text -------
def text_width(s, scale, gap=None):
    if gap is None:
        gap = max(1, scale // 2)
    return len(s) * (5 * scale + gap) - gap


def draw_text(x, y, s, scale, color, gap=None):
    if gap is None:
        gap = max(1, scale // 2)
    cx = x
    for ch in s:
        glyph = FONT.get(ch.upper(), FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + col * scale + scale - 1,
                              y + row * scale + scale - 1, color)
        cx += 5 * scale + gap
    return cx


def draw_text_center(cx, y, s, scale, color, gap=None):
    draw_text(cx - text_width(s, scale, gap) // 2, y, s, scale, color, gap)


# -------------------------------------------------------------- music ------
# Treble staff: top line F5 at y=430, 22 px between lines.
LINE_TOP = 430
STEP = 11  # one diatonic step = half the line spacing
# y of E4 (bottom line) = 518. Pitch steps counted up from E4.
PITCH_Y = {"E4": 518}
NOTES = [
    ("C4", 261.6, 540),   # one ledger line below the staff
    ("E4", 329.6, 518),   # bottom line
    ("G4", 392.0, 496),   # second line
    ("C5", 523.3, 463),   # third space
    ("E5", 659.3, 441),   # top space
    ("D5", 587.3, 452),   # fourth line
    ("C5", 523.3, 463),
    ("G4", 392.0, 496),
]
NOTE_X0 = 205
NOTE_DX = 94
STAFF_X0 = 168
STAFF_X1 = 888


def draw_clef():
    import math
    # Stylised treble clef: tall sweep, top loop, bottom spiral.
    cx = 118
    line(cx - 2, 398, cx + 2, 596, GOLD, 3)          # main sweep
    ellipse_outline(cx, 436, 15, 24, GOLD, 3)        # top loop
    ellipse_outline(cx, 512, 26, 30, GOLD, 3)        # bottom spiral
    ellipse_outline(cx, 512, 16, 19, GOLD, 2)        # inner spiral
    fill_ellipse(cx, 512, 7, 7, GOLD)                # spiral centre
    line(cx - 14, 596, cx + 22, 566, GOLD, 2)        # tail flick
    line(cx - 12, 402, cx + 10, 388, GOLD, 2)        # top hook


def draw_note(cx, cy, stem_up=True):
    if cy == 540:  # C4 ledger line
        hline(cx - 26, cx + 26, cy, GOLD, 3)
    fill_ellipse(cx, cy, 17, 12, CREAM)
    fill_ellipse(cx, cy, 12, 8, WHITE)
    if stem_up:
        vline(cx + 15, cy - 66, cy, GOLD, 3)
    else:
        vline(cx - 17, cy, cy + 66, GOLD, 3)


def draw_staff():
    for i in range(5):
        y = LINE_TOP + i * 22
        hline(STAFF_X0, STAFF_X1, y, GOLD_DIM, 2)
    vline(STAFF_X0, LINE_TOP, LINE_TOP + 88, GOLD, 2)
    # final double bar
    vline(STAFF_X1 - 8, LINE_TOP, LINE_TOP + 88, GOLD, 2)
    fill_rect(STAFF_X1 - 4, LINE_TOP, STAFF_X1, LINE_TOP + 88, GOLD)


# -------------------------------------------------------------- main -------
def build():
    # vertical navy gradient
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(NAVY_TOP[i] + (NAVY_BOT[i] - NAVY_TOP[i]) * t)
                  for i in range(3))
        base = y * W * 3
        for x in range(W):
            px[base], px[base + 1], px[base + 2] = c
            base += 3

    # staff band
    fill_rect(56, 372, 968, 668, BAND)
    hline(56, 968, 372, GOLD_DIM, 2)
    hline(56, 968, 668, GOLD_DIM, 2)

    # double gold frame
    for t in range(3):
        hline(24 + t, 999 - t, 24 + t, GOLD)
        hline(24 + t, 999 - t, 999 - t, GOLD)
        vline(24 + t, 24, 999, GOLD)
        vline(999 - t, 24, 999, GOLD)
    hline(40, 984, 40, GOLD_DIM, 1)
    hline(40, 984, 984, GOLD_DIM, 1)
    vline(40, 40, 984, GOLD_DIM)
    vline(984, 40, 984, GOLD_DIM)
    for cx, cy in ((24, 24), (1000, 24), (24, 1000), (1000, 1000)):
        diamond(cx, cy, 10, GOLD)

    # header
    draw_text_center(512, 66, "SYMPHONY PRELUDE", 3, GOLD, gap=6)
    draw_text_center(512, 112, "Your Melody", 7, CREAM)
    hline(352, 672, 196, GOLD_DIM, 2)
    diamond(512, 197, 8, GOLD)

    # staff + clef + notes
    draw_staff()
    draw_clef()
    for i, (name, freq, cy) in enumerate(NOTES):
        cx = NOTE_X0 + i * NOTE_DX
        draw_note(cx, cy)
        draw_text_center(cx, 566, name, 3, CREAM)
        draw_text_center(cx, 602, "%.1f Hz" % freq, 2, GOLD)

    # Melody No. badge
    round_rect(232, 700, 792, 876, 26, GOLD, thick=4, fill=(11, 20, 58))
    draw_text_center(512, 722, "MELODY No.", 3, GOLD, gap=6)
    draw_text_center(512, 768, "0427", 10, CREAM, gap=12)
    diamond(300, 808, 7, GOLD)
    diamond(724, 808, 7, GOLD)

    # footer
    draw_text_center(512, 928, "EIGHT NOTES - ONE PRELUDE", 2, SOFT, gap=4)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out_dir, "entry.png")
    build()
    n = write_png(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, n, W, H))


if __name__ == "__main__":
    main()
