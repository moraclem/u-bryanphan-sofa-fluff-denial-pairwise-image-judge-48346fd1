#!/usr/bin/env python3
"""Sofa Fluff Denial - one editorial cartoon, drawn in pure stdlib Python.

A very proud golden retriever sits in a sea of exploded cushion stuffing,
side-eyeing the viewer, while the torn sofa cushion behind him tells the
real story. Everything is rasterised by hand (scanline fills at 2x, then
box-downsampled) and encoded as a PNG with zlib/struct. No assets, no
randomness beyond a fixed seed: same bytes on every run.
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersample factor for anti-aliasing
IW, IH = W * SS, H * SS
buf = bytearray(IW * IH * 3)

# ---------------------------------------------------------------- palette
INK    = (74, 46, 27)       # warm dark-brown outline
WALL   = (246, 227, 197)
WALL_D = (232, 205, 165)
FLOOR  = (176, 122, 79)
FLOOR_D = (150, 100, 62)
RUG    = (196, 83, 59)
RUG_D  = (164, 62, 42)
SOFA   = (31, 122, 114)
SOFA_L = (42, 148, 138)
SOFA_D = (22, 99, 92)
GOLD   = (232, 169, 76)
GOLD_D = (201, 127, 46)
CREAM  = (247, 220, 168)
FLUFF  = (255, 255, 255)
FLUFF_S = (214, 228, 240)   # fluff shadow, cool so it never reads as fur
NOSE   = (58, 36, 28)
PINK   = (238, 150, 150)


def put(x, y, c):
    if 0 <= x < IW and 0 <= y < IH:
        i = (y * IW + x) * 3
        buf[i:i + 3] = bytes(c)


def hline(x0, x1, y, c):
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0)
    x1 = min(IW - 1, x1)
    if x1 < x0:
        return
    i = (y * IW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def S(v):
    return int(round(v * SS))


def rect(x, y, w, h, c):
    for yy in range(S(y), S(y + h)):
        hline(S(x), S(x + w) - 1, yy, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    for yy in range(cy - ry, cy + ry + 1):
        t = (yy - cy) / ry if ry else 0
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        hline(cx - dx, cx + dx, yy, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(pts, c):
    """Scanline polygon fill; pts in 1024-space."""
    p = [(S(x), S(y)) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(p)
        for i in range(n):
            x0, y0 = p[i]
            x1, y1 = p[(i + 1) % n]
            if y0 == y1:
                continue
            if min(y0, y1) <= yy < max(y0, y1):
                nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            hline(int(math.ceil(nodes[i])), int(math.floor(nodes[i + 1])), yy, c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c)


def line(x0, y0, x1, y1, w, c):
    """Thick line with round caps."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
    circle(x0, y0, w / 2, c)
    circle(x1, y1, w / 2, c)


def outline_ellipse(cx, cy, rx, ry, fill, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, fill)


def outline_rrect(x, y, w, h, r, fill, ow=7):
    rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, INK)
    rrect(x, y, w, h, r, fill)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    """Thick elliptical arc, angles in degrees (0 = +x, CCW positive up)."""
    steps = max(8, int(abs(a1 - a0) / 4))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pt = (cx + rx * math.cos(a), cy - ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], w, c)
        prev = pt


def fluff(cx, cy, r, seed):
    """A scalloped cloud of stuffing: shaded lobes, white tops, ink rim."""
    lobes = []
    n = 7
    for i in range(n):
        a = seed + i * 2 * math.pi / n
        d = r * (0.52 + 0.16 * math.sin(seed * 3 + i * 2.3))
        lobes.append((cx + d * math.cos(a), cy + d * math.sin(a) * 0.78,
                      r * (0.46 + 0.13 * math.cos(seed + i * 1.7))))
    lobes.append((cx, cy, r * 0.62))
    for x, y, rr in lobes:                       # ink rim
        circle(x, y, rr + 5, INK)
    for x, y, rr in lobes:                       # cool shadow base
        circle(x, y + rr * 0.16, rr, FLUFF_S)
    for x, y, rr in lobes:                       # white top
        circle(x, y - rr * 0.14, rr * 0.94, FLUFF)


# ------------------------------------------------------------------- font
# Tiny 5x7 bitmap font, only the glyphs the denial line needs.
FONT = {
    'I': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'N': ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    'G': [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'C': [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    '.': [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ' ': ["....."] * 7,
}


def text(cx, cy, s, px, c):
    """Centred chunky text; px = size of one font pixel."""
    w = len(s) * 6 * px - px
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == '#':
                    rrect(x + col * px, cy + row * px, px * 1.12, px * 1.12,
                          px * 0.32, c)
        x += 6 * px


# ------------------------------------------------------------------ scene
def draw():
    # wall + floor
    rect(0, 0, 1024, 648, WALL)
    for i in range(6):                            # subtle wall stripes
        rect(60 + i * 170, 0, 46, 648, WALL_D)
    rect(0, 648, 1024, 376, FLOOR)
    for i in range(5):                            # floorboards
        rect(0, 648 + i * 76, 1024, 6, FLOOR_D)
    rect(0, 636, 1024, 14, FLOOR_D)               # skirting

    # crooked picture frame, top-left (collateral damage)
    cx, cy, ang = 178, 168, math.radians(-9)
    def rot(x, y):
        return (cx + x * math.cos(ang) - y * math.sin(ang),
                cy + x * math.sin(ang) + y * math.cos(ang))
    poly([rot(-118, -92), rot(118, -92), rot(118, 92), rot(-118, 92)], INK)
    poly([rot(-104, -78), rot(104, -78), rot(104, 78), rot(-104, 78)],
         (140, 196, 214))
    poly([rot(-104, 78), rot(-30, -6), rot(28, 34), rot(70, -18),
          rot(104, 78)], (94, 158, 96))           # hills
    bx, by = rot(52, -42)
    circle(bx, by, 26, (250, 205, 84))            # sun

    # rug
    ellipse(512, 905, 452, 118, INK)
    ellipse(512, 905, 444, 110, RUG)
    ellipse(512, 905, 372, 84, RUG_D)
    ellipse(512, 905, 300, 60, RUG)

    # ---- sofa ---------------------------------------------------------
    outline_rrect(72, 318, 880, 364, 56, SOFA)            # back
    outline_rrect(98, 342, 392, 268, 44, SOFA_L)          # back cushion L
    outline_rrect(534, 342, 392, 268, 44, SOFA_L)         # back cushion R
    # burst hole high on the right back cushion, clear of the dog's ear:
    # jagged tear, dark inside, torn fabric flaps, stuffing erupting out
    tear = [(762, 382), (824, 356), (852, 416), (916, 396), (934, 468),
            (876, 494), (896, 552), (822, 538), (786, 578), (764, 508),
            (716, 486), (736, 428)]
    poly([(x, y) for x, y in tear], INK)
    inner = [(x + (826 - x) * 0.12, y + (466 - y) * 0.12) for x, y in tear]
    poly(inner, (16, 66, 62))
    poly([(762, 382), (716, 340), (800, 352)], SOFA_D)    # fabric flaps
    poly([(916, 396), (962, 362), (934, 468)], SOFA_D)
    poly([(786, 578), (748, 624), (852, 566)], SOFA_D)
    fluff(826, 452, 104, 1.3)                             # eruption
    fluff(908, 378, 56, 4.1)
    fluff(742, 368, 48, 2.6)
    for mx, my, dx, dy in ((706, 330, -26, -34), (962, 470, 30, -22),
                           (940, 596, 34, 14)):
        line(mx, my, mx + dx, my + dy, 9, INK)            # pop lines
    # seat cushions + arms + base
    outline_rrect(138, 606, 364, 104, 30, SOFA_L)
    outline_rrect(522, 606, 364, 104, 30, SOFA_D)         # squashed, guilty
    outline_rrect(40, 496, 122, 256, 48, SOFA)            # arm L
    outline_rrect(862, 496, 122, 256, 48, SOFA)           # arm R
    rect(120, 752, 784, 26, SOFA_D)
    for fx in (150, 848):                                 # feet
        poly([(fx, 778), (fx + 34, 778), (fx + 28, 812), (fx + 6, 812)], INK)

    # stuffing spilling from seat onto floor, behind the dog
    fluff(300, 716, 96, 0.7)
    fluff(724, 722, 104, 3.4)
    fluff(512, 760, 88, 5.2)

    # ---- the dog ------------------------------------------------------
    # tail sweeping out round the right haunch, fluff stuck on the tip
    arc(668, 820, 216, 110, -52, 46, 66, INK)
    arc(668, 820, 216, 110, -52, 46, 50, GOLD_D)
    arc(668, 820, 216, 110, -52, 10, 18, GOLD)
    # haunches
    outline_ellipse(330, 806, 118, 128, GOLD)
    outline_ellipse(694, 806, 118, 128, GOLD)
    # body: proud upright chest
    outline_ellipse(512, 672, 196, 238, GOLD)
    ellipse(512, 706, 132, 186, CREAM)                    # cream chest
    for tx, ty in ((512, 596), (466, 646), (558, 646), (512, 696)):
        line(tx - 26, ty - 16, tx, ty + 14, 7, GOLD_D)    # chest tufts
        line(tx + 26, ty - 16, tx, ty + 14, 7, GOLD_D)
    # left front leg, planted straight and dignified
    outline_rrect(402, 706, 84, 206, 38, GOLD)
    outline_ellipse(444, 926, 68, 36, GOLD)               # paw
    line(422, 912, 422, 942, 6, INK)
    line(464, 912, 464, 942, 6, INK)
    # right front leg raised in a shrug: "who, me?"
    line(636, 640, 764, 560, 86, INK)
    line(636, 640, 764, 560, 68, GOLD)
    outline_ellipse(786, 540, 58, 66, GOLD)               # raised paw
    ellipse(786, 552, 30, 36, PINK)                       # paw pad
    for tx, ty in ((748, 512), (786, 498), (824, 512)):  # toe beans
        circle(tx, ty, 13, PINK)
    # ears: long, floppy, darker
    outline_ellipse(356, 430, 66, 148, GOLD_D)
    outline_ellipse(668, 430, 66, 148, GOLD_D)
    ellipse(362, 452, 34, 104, (176, 104, 36))
    ellipse(662, 452, 34, 104, (176, 104, 36))
    # head, chin up
    outline_ellipse(512, 396, 178, 162, GOLD)
    ellipse(512, 318, 150, 84, (240, 186, 96))            # forehead light
    # muzzle pushed up and to the side, smug
    outline_ellipse(528, 486, 104, 72, CREAM)
    outline_ellipse(528, 446, 44, 32, NOSE)
    circle(512, 434, 12, (120, 92, 80))                   # nose shine
    arc(528, 486, 58, 40, 205, 320, 9, INK)               # smug smile
    line(528, 478, 528, 500, 7, INK)
    # eyes: heavy lids, pupils slid hard left - pure side-eye
    for ex in (436, 592):
        outline_ellipse(ex, 382, 42, 46, FLUFF, ow=6)
        circle(ex - 20, 390, 21, NOSE)                    # pupil, far left
        circle(ex - 27, 382, 7, FLUFF)                    # glint
        arc(ex, 368, 46, 40, 18, 162, 13, GOLD_D)         # droopy lid
        arc(ex, 368, 46, 40, 18, 162, 5, INK)
    # raised innocent brows
    arc(436, 316, 52, 30, 25, 155, 11, INK)
    arc(592, 316, 52, 30, 25, 155, 11, INK)
    # cheek blush of pure innocence
    ellipse(392, 468, 34, 20, (242, 178, 130))
    ellipse(640, 468, 34, 20, (242, 178, 130))

    # ---- fluff everywhere --------------------------------------------
    fluff(196, 884, 108, 2.2)                             # big pile L
    fluff(836, 892, 100, 5.9)                             # big pile R
    fluff(616, 956, 66, 0.4)                              # at his feet
    fluff(120, 700, 56, 3.0)
    fluff(912, 688, 60, 1.8)
    for fx, fy, fr, sd in ((250, 560, 34, 1.0), (806, 300, 38, 2.0),
                           (700, 210, 30, 3.0), (318, 300, 28, 4.0),
                           (150, 420, 30, 5.0), (890, 500, 34, 0.5),
                           (420, 168, 26, 2.4), (96, 300, 24, 4.4)):
        fluff(fx, fy, fr, sd)                             # floating puffs
    fluff(468, 242, 46, 2.9)                              # THE TELL: on head
    fluff(884, 884, 40, 1.1)                              # on the tail tip
    fluff(836, 596, 30, 3.7)                              # caught on raised paw

    # ---- speech bubble -------------------------------------------------
    poly([(620, 198), (664, 272), (700, 192)], INK)       # tail outline
    poly([(628, 194), (662, 254), (692, 188)], FLUFF)
    outline_rrect(330, 32, 664, 172, 52, FLUFF, ow=8)
    text(662, 62, "IT WAS LIKE THAT", 6.6, INK)
    text(662, 128, "WHEN I GOT HERE.", 6.6, INK)


# ------------------------------------------------------------------- PNG
def encode_png():
    """Box-downsample SSxSS, then write a plain RGB PNG."""
    raw = bytearray()
    for y in range(H):
        raw.append(0)                                     # filter: none
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * IW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    out = sys.argv[1] if len(sys.argv) > 1 else os.environ.get(
        "ENTRY_OUT", "/output/entry.png")
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as f:
        f.write(encode_png())


if __name__ == "__main__":
    main()
