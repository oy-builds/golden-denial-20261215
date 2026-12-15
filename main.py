#!/usr/bin/env python3
"""Golden Denial.

One editorial cartoon: a golden retriever sits proudly, chin up and
side-eyeing the viewer, in the middle of a sofa cushion that has
exploded. White fluff drifts over the sofa, the rug and the dog
itself -- including a small crown of it on his head. His entire
defence, in a speech bubble, is one word: WHAT?

Pure Python standard library. A small scanline rasterizer draws bold
flat shapes at 2x resolution, box-downsamples to 1024x1024 for clean
edges, and encodes the PNG by hand (zlib + struct). No randomness,
no fonts, no network: byte-identical output on every run.
"""

import math
import os
import struct
import zlib

S = 2                    # supersampling factor
W = H = 1024             # final size
CW, CH = W * S, H * S    # canvas size

# Palette -------------------------------------------------------------
INK = (43, 38, 52)
WALL = (250, 231, 196)
ARCH = (246, 198, 141)
FLOOR = (206, 112, 78)
RUG = (238, 166, 112)
RUG_RING = (222, 138, 88)
TEAL = (31, 122, 128)
TEAL_D = (21, 92, 100)
TEAL_L = (70, 160, 162)
TEAL_XL = (96, 182, 180)
GOLD = (233, 166, 66)
GOLD_D = (196, 116, 36)
GOLD_XD = (168, 92, 28)
CREAM = (252, 231, 186)
CHEST = (250, 222, 168)
FLUFF = (255, 253, 248)
FLUFF_SH = (219, 228, 240)
FLUFF_OL = (148, 164, 186)
RED = (214, 62, 72)
PINK = (244, 170, 150)
WHITE = (255, 255, 255)
GREY = (120, 124, 140)


class Canvas:
    def __init__(self):
        self.px = bytearray(bytes(WALL) * (CW * CH))

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        base = (y * CW + x0) * 3
        n = x1 - x0 + 1
        self.px[base:base + n * 3] = bytes(color) * n

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * S), int(y1 * S) + 1):
            self._span(y, int(x0 * S), int(x1 * S), color)

    def ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        y_lo = int((cy - ry) * S)
        y_hi = int((cy + ry) * S)
        for y in range(y_lo, y_hi + 1):
            t = ((y / S) - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(y, int((cx - dx) * S), int((cx + dx) * S), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def ell_ol(self, cx, cy, rx, ry, fill, ol=INK, w=7):
        self.ellipse(cx, cy, rx + w, ry + w, ol)
        self.ellipse(cx, cy, rx, ry, fill)

    def rrect(self, x0, y0, x1, y1, r, color):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def rrect_ol(self, x0, y0, x1, y1, r, fill, ol=INK, w=7):
        self.rrect(x0 - w, y0 - w, x1 + w, y1 + w, r + w, ol)
        self.rrect(x0, y0, x1, y1, r, fill)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        y_lo, y_hi = int(min(ys) * S), int(max(ys) * S)
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            fy = y / S
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[i] * S), int(xs[i + 1] * S), color)

    def line(self, x1, y1, x2, y2, w, color):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, color)

    def polyline(self, pts, w, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], w, color)

    def poly_ol(self, pts, fill, ol=INK, w=7):
        self.poly(pts, fill)
        self.polyline(pts + [pts[0]], w, ol)

    def arc(self, cx, cy, rx, ry, a0, a1, w, color):
        steps = max(8, int(abs(a1 - a0) * 40))
        pts = []
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, w, color)

    def cloud(self, puffs, ol_w=5):
        """A fluff cluster: scalloped outline, white body, fibre strokes.

        Irregular overlapping puffs plus short curved fibre marks keep
        it reading as cushion stuffing rather than soap foam.
        """
        for x, y, r in puffs:
            self.circle(x, y, r + ol_w, FLUFF_OL)
        for x, y, r in puffs:
            self.circle(x, y, r, FLUFF)
        for x, y, r in puffs:
            if r >= 36:
                self.ellipse(x + r * 0.20, y + r * 0.58,
                             r * 0.50, r * 0.24, FLUFF_SH)
            if r >= 42:
                self.line(x - r * 0.42, y - r * 0.18,
                          x - r * 0.10, y - r * 0.34, 4, FLUFF_OL)
                self.line(x + r * 0.08, y + r * 0.30,
                          x + r * 0.40, y + r * 0.14, 4, FLUFF_OL)


# Tiny 5x7 bitmap lettering for the one-word defence ------------------
FONT = {
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
}


def draw_text(c, text, cx, cy, cell=10, gap=11, color=INK):
    width = len(text) * (5 * cell + gap) - gap
    x = cx - width / 2
    y = cy - 7 * cell / 2
    for ch in text:
        for row_i, row in enumerate(FONT[ch]):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    c.rect(x + col_i * cell, y + row_i * cell,
                           x + (col_i + 1) * cell,
                           y + (row_i + 1) * cell, color)
        x += 5 * cell + gap


def draw():
    c = Canvas()

    # Room ------------------------------------------------------------
    c.ellipse(512, 500, 392, 392, ARCH)                 # sun arch
    c.rect(0, 828, 1024, 1024, FLOOR)
    c.line(0, 828, 1024, 828, 8, INK)
    c.ellipse(512, 918, 448, 92, RUG_RING)
    c.ellipse(512, 914, 420, 82, RUG)
    c.ellipse(512, 914, 330, 58, RUG_RING)
    c.ellipse(512, 914, 300, 48, RUG)

    # Crooked picture frame, knocked askew by the blast ---------------
    frame = [(96, 118), (268, 92), (292, 252), (120, 278)]
    c.poly_ol(frame, GOLD_D, w=8)
    inner = [(118, 136), (252, 116), (272, 236), (138, 256)]
    c.poly(inner, CREAM)
    # little bone portrait inside
    c.line(158, 210, 232, 162, 20, WHITE)
    for bx, by in ((150, 198), (162, 222), (226, 150), (240, 174)):
        c.circle(bx, by, 15, WHITE)
    c.line(158, 210, 232, 162, 4, FLUFF_OL)

    # Sofa ------------------------------------------------------------
    c.ellipse(512, 838, 430, 44, (178, 92, 62))         # shadow
    c.rrect_ol(108, 352, 916, 700, 72, TEAL)             # back
    c.rrect(140, 384, 388, 640, 46, TEAL_L)              # back cushions
    c.rrect(636, 384, 884, 640, 46, TEAL_L)
    c.rrect(404, 384, 620, 640, 46, TEAL_L)
    for x in (396, 628):                                 # seams
        c.line(x, 396, x, 628, 6, TEAL_D)
    for bx, by in ((264, 512), (512, 470), (760, 512)):  # buttons
        c.circle(bx, by, 11, TEAL_D)
    c.rrect_ol(150, 652, 874, 812, 40, TEAL_D)           # seat base
    c.rrect_ol(196, 618, 424, 728, 38, TEAL_XL)          # intact cushions
    c.rrect_ol(600, 618, 828, 728, 38, TEAL_XL)
    c.line(216, 700, 404, 700, 6, TEAL)
    c.line(620, 700, 808, 700, 6, TEAL)
    c.rrect_ol(72, 528, 206, 798, 56, TEAL)              # arms
    c.rrect_ol(818, 528, 952, 798, 56, TEAL)
    c.ellipse(139, 562, 50, 24, TEAL_L)
    c.ellipse(885, 562, 50, 24, TEAL_L)
    for lx in (196, 800):                                # legs
        c.poly_ol([(lx, 806), (lx + 34, 806), (lx + 26, 852),
                   (lx + 8, 852)], GOLD_XD, w=6)

    # The burst centre cushion: dark hole, torn flaps, springs -------
    hole = [(424, 636), (470, 612), (512, 640), (556, 610), (602, 638),
            (612, 700), (566, 736), (512, 714), (458, 738), (414, 698)]
    c.poly_ol(hole, (18, 58, 66), w=7)
    flaps = [
        ([(430, 640), (356, 576), (398, 676)], TEAL_L),
        ([(594, 640), (672, 572), (630, 678)], TEAL_L),
        ([(470, 622), (448, 540), (522, 600)], TEAL_XL),
        ([(560, 620), (596, 538), (512, 598)], TEAL),
    ]
    for pts, col in flaps:
        c.poly_ol(pts, col, w=6)
    for sx, lean in ((452, -16), (576, 16)):             # escaped springs
        pts = [(sx + (lean if i % 2 else -lean), 660 - i * 17)
               for i in range(6)]
        c.polyline(pts, 7, GREY)

    # Eruption of fluff behind and beside the dog ---------------------
    c.cloud([(330, 620, 62), (392, 566, 74), (468, 536, 66),
             (560, 536, 66), (636, 568, 74), (696, 624, 62),
             (300, 688, 54), (724, 690, 54)])
    c.cloud([(252, 640, 38), (300, 664, 30), (772, 640, 38),
             (724, 664, 30)])                            # on side cushions
    c.cloud([(136, 532, 30), (168, 552, 22), (888, 532, 30),
             (856, 552, 22)])                            # on the arms

    # Torn cushion cover flung wide, springs escaping beside the dog --
    c.poly_ol([(396, 628), (300, 548), (322, 618), (252, 586),
               (300, 676), (382, 700)], TEAL_L, w=6)
    c.poly_ol([(628, 628), (724, 548), (702, 618), (772, 586),
               (724, 676), (642, 700)], TEAL_L, w=6)
    for sx, lean in ((288, -15), (736, 15)):
        pts = [(sx + (lean if i % 2 else -lean), 690 - i * 19)
               for i in range(6)]
        c.polyline(pts, 7, GREY)
        c.circle(pts[-1][0], pts[-1][1] - 8, 9, GREY)

    # Tail sweeping out to the right, feathered, fluff on the tip -----
    # Densely sampled tapered circles keep the curve smooth.
    tail_pts = [(640, 758), (712, 744), (768, 706), (800, 650),
                (806, 596)]
    samples = []
    for (x1, y1), (x2, y2) in zip(tail_pts, tail_pts[1:]):
        for i in range(14):
            t = i / 14
            samples.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t))
    samples.append(tail_pts[-1])
    for grow, col, dx, dy in ((7, INK, 0, 0), (0, GOLD, 0, 0),
                              (-16, CHEST, -5, 9)):
        for i, (tx, ty) in enumerate(samples):
            tr = 40 - 19 * i / (len(samples) - 1) + grow
            if tr > 4:
                c.circle(tx + dx, ty + dy, tr, col)
    c.cloud([(810, 574, 24), (836, 596, 17), (788, 556, 15)])

    # The dog: proud sit, chest out -----------------------------------
    c.ell_ol(512, 676, 178, 168, GOLD)                   # haunches/body
    c.ellipse(356, 780, 74, 48, GOLD)                    # hind legs
    c.ellipse(668, 780, 74, 48, GOLD)
    c.ell_ol(512, 648, 108, 142, CHEST, ol=GOLD_D, w=5)  # chest
    for i in range(4):                                   # chest feathering
        y = 566 + i * 44
        c.arc(512, y, 62 - i * 6, 30, math.radians(25),
              math.radians(155), 6, GOLD)
    c.rrect_ol(434, 646, 494, 804, 30, GOLD)             # front legs
    c.rrect_ol(530, 646, 590, 804, 30, GOLD)

    # Front fluff mound he is enthroned in ----------------------------
    c.cloud([(330, 792, 58), (420, 820, 66), (512, 834, 70),
             (606, 820, 66), (696, 792, 58), (262, 828, 44),
             (762, 828, 44)])
    # A torn flap of cushion cover draped over the mound, stitches out
    c.poly_ol([(428, 836), (596, 836), (578, 904), (542, 876),
               (512, 910), (480, 876), (446, 902)], TEAL, w=6)
    for sx in range(448, 572, 20):
        c.line(sx, 854, sx + 10, 854, 4, CREAM)
    # Paws placed neatly on top of the evidence
    for px in (464, 560):
        c.ell_ol(px, 806, 38, 28, CREAM, w=6)
        for tx in (-15, 0, 15):
            c.line(px + tx, 789, px + tx, 808, 5, GOLD_D)
    for px in (316, 708):                                # hind paws, lower
        c.ell_ol(px, 850, 47, 27, CREAM, w=6)
        for tx in (-15, 0, 15):
            c.line(px + tx, 835, px + tx, 852, 5, GOLD_D)

    # Head -------------------------------------------------------------
    c.ell_ol(378, 448, 64, 128, GOLD_D)                  # floppy ears
    c.ell_ol(646, 448, 64, 128, GOLD_D)
    c.ellipse(386, 470, 34, 88, GOLD_XD)
    c.ellipse(638, 470, 34, 88, GOLD_XD)
    c.ell_ol(512, 408, 154, 140, GOLD)                   # skull
    c.poly([(452, 292), (486, 252), (512, 288), (540, 250),
            (570, 292), (512, 276)], GOLD)               # forehead tuft
    c.ellipse(420, 486, 56, 44, CHEST)                   # cheeks
    c.ellipse(604, 486, 56, 44, CHEST)
    c.ellipse(392, 472, 30, 18, PINK)                    # blush
    c.ellipse(632, 472, 30, 18, PINK)

    # Half-lidded side-eye: pupils slid hard away from the wreckage
    for ex in (452, 572):
        c.ell_ol(ex, 400, 31, 36, WHITE, w=6)
        c.circle(ex - 13, 404, 14, INK)
        c.circle(ex - 17, 398, 5, WHITE)
        c.ellipse(ex, 360, 36, 23, GOLD)                 # smug lowered lid
        c.arc(ex, 380, 32, 15, math.radians(15),
              math.radians(165), 7, GOLD_XD)             # lid line
    # One brow raised in outrage, the other flat with contempt
    c.arc(452, 344, 40, 20, math.radians(200), math.radians(340), 10, GOLD_XD)
    c.line(532, 352, 612, 344, 10, GOLD_XD)

    # Muzzle, nose, and the smallest possible smirk
    c.ell_ol(512, 482, 90, 64, CREAM, ol=GOLD_D, w=5)
    c.ell_ol(512, 452, 36, 26, INK, ol=INK, w=2)
    c.ellipse(500, 443, 12, 7, (110, 108, 128))
    c.line(512, 478, 512, 498, 6, GOLD_XD)
    c.arc(500, 492, 34, 22, math.radians(15), math.radians(105), 7, INK)
    c.arc(548, 488, 26, 18, math.radians(30), math.radians(120), 7, INK)

    # Collar and tag, worn like a medal
    c.arc(512, 492, 118, 92, math.radians(28), math.radians(152), 30, RED)
    c.arc(512, 492, 118, 92, math.radians(28), math.radians(152), 34, INK)
    c.arc(512, 492, 118, 92, math.radians(28), math.radians(152), 24, RED)
    c.ell_ol(512, 596, 24, 24, (250, 200, 70), w=5)
    c.circle(512, 596, 7, GOLD_XD)

    # Fluff he is definitely not wearing: crown, ear, nose ------------
    c.cloud([(424, 282, 30), (464, 264, 23), (392, 304, 20),
             (448, 296, 18)])
    c.cloud([(352, 560, 24), (326, 584, 17), (376, 582, 15)])
    c.cloud([(566, 438, 14), (584, 452, 10)])

    # Speech bubble: the entire defence --------------------------------
    c.poly_ol([(676, 196), (612, 292), (726, 208)], WHITE, w=7)
    c.rrect_ol(642, 58, 972, 212, 48, WHITE, w=8)
    draw_text(c, "WHAT?", 807, 135, cell=11, gap=12)

    # Floating and fallen fluff ----------------------------------------
    c.cloud([(238, 420, 26), (272, 448, 19)])
    c.cloud([(786, 356, 24), (820, 382, 17)])
    c.cloud([(150, 880, 40), (212, 900, 32), (96, 908, 28)])
    c.cloud([(874, 880, 40), (812, 900, 32), (928, 908, 28)])
    c.cloud([(420, 934, 24), (452, 948, 17), (606, 940, 22),
             (574, 952, 15)])
    for fx, fy, fr in ((300, 300, 15), (700, 272, 13), (180, 640, 14),
                       (852, 690, 15), (512, 168, 12), (356, 176, 11)):
        c.cloud([(fx, fy, fr), (fx + fr, fy + fr // 2, fr * 2 // 3),
                 (fx - fr // 2, fy + fr * 2 // 3, fr // 2)])
    # Torn scrap of cushion cover on the rug, still stuffed
    c.poly_ol([(742, 918), (826, 896), (852, 942), (768, 962)], TEAL_L, w=6)
    c.cloud([(798, 916, 24), (830, 934, 17)])

    return c


def encode_png(c):
    """Box-downsample 2x -> 1024x1024 and encode a PNG by hand."""
    raw = bytearray()
    px = c.px
    for y in range(H):
        raw.append(0)                                    # filter: none
        row0 = (2 * y) * CW * 3
        row1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            for ch in range(3):
                raw.append((px[i0 + ch] + px[i0 + 3 + ch] +
                            px[i1 + ch] + px[i1 + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    png = encode_png(draw())
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as f:
        f.write(png)
    print(f"wrote {out} ({len(png)} bytes)")


if __name__ == "__main__":
    main()
