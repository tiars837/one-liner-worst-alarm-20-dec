#!/usr/bin/env python3
"""World's worst alarm clock vs an impossibly sleepy orange cat.

Procedural cartoon rendered with the standard library only: shapes are
rasterised on a supersampled canvas, box-downscaled, and written as PNG.
No text appears anywhere in the picture.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
CW = CH = W * SS


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def set(self, x, y, col):
        if 0 <= x < CW and 0 <= y < CH:
            i = (y * CW + x) * 3
            self.px[i:i + 3] = bytes(col)

    def blend(self, x, y, col, a):
        if 0 <= x < CW and 0 <= y < CH:
            i = (y * CW + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - a) + col[k] * a)

    def span(self, y, x0, x1, col, a=1.0):
        x0 = max(0, x0)
        x1 = min(CW, x1)
        if x1 <= x0 or not (0 <= y < CH):
            return
        i0 = (y * CW + x0) * 3
        i1 = (y * CW + x1) * 3
        if a >= 1.0:
            self.px[i0:i1] = bytes(col) * (x1 - x0)
        else:
            for i in range(i0, i1, 3):
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - a) + col[k] * a)

    def rect(self, x0, y0, x1, y1, col):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(y, int(x0 * SS), int(x1 * SS), col)

    def vgrad(self, x0, y0, x1, y1, top, bot):
        for y in range(int(y0 * SS), int(y1 * SS)):
            t = (y / SS - y0) / max(1.0, y1 - y0)
            col = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            self.span(y, int(x0 * SS), int(x1 * SS), col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0, a=1.0):
        if rot:
            pts = []
            ca, sa = math.cos(rot), math.sin(rot)
            for i in range(56):
                t = i * math.tau / 56
                u, v = rx * math.cos(t), ry * math.sin(t)
                pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
            self.poly(pts, col, a)
            return
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (y / SS - cy) / ry
            if abs(dy) >= 1.0:
                continue
            half = rx * math.sqrt(1.0 - dy * dy)
            self.span(y, int((cx - half) * SS), int((cx + half) * SS), col, a)

    def circle(self, cx, cy, r, col, a=1.0):
        self.ellipse(cx, cy, r, r, col, 0.0, a)

    def ring(self, cx, cy, r, thick, col, a0=0.0, a1=math.tau):
        if a1 < a0:
            a1 += math.tau
        steps = max(8, int((a1 - a0) * r / 4))
        prev = None
        for i in range(steps + 1):
            ang = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(ang), cy + r * math.sin(ang))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], thick, col)
            prev = p

    def poly(self, pts, col, a=1.0):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(int(min(ys) * SS), int(max(ys) * SS)):
            yy = y / SS
            nodes = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) / (y1 - y0) * (x1 - x0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(nodes[i] * SS), int(nodes[i + 1] * SS), col, a)

    def line(self, x0, y0, x1, y1, thick, col):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / max(2.0, thick / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, col)

    def curve(self, pts, thick, col):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      thick, col)


def bez(p0, p1, p2, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return out


INK = C("#263238")


def outline_ellipse(cv, cx, cy, rx, ry, col, rot=0.0, thick=7):
    cv.ellipse(cx, cy, rx + thick / 2, ry + thick / 2, INK, rot)
    cv.ellipse(cx, cy, rx, ry, col, rot)


def draw():
    cv = Canvas()
    # --- room at dawn ---
    cv.vgrad(0, 0, W, 760, C("#2e5f6e"), C("#7fb3a3"))
    cv.rect(0, 760, W, H, C("#8a5a3b"))
    for i in range(6):
        cv.rect(0, 790 + i * 42, W, 796 + i * 42, C("#75502f"))
    cv.ellipse(560, 940, 470, 78, C("#b85450"))
    cv.ellipse(560, 940, 400, 58, C("#d98a68"))
    cv.ellipse(560, 940, 320, 40, C("#e8b07d"))
    # window with sunrise, top left
    cv.rect(56, 56, 330, 420, C("#5d4037"))
    cv.vgrad(76, 76, 310, 400, C("#ffd98a"), C("#ff9e6e"))
    cv.circle(193, 330, 74, C("#fff3b0"))
    cv.rect(186, 76, 200, 400, C("#5d4037"))
    cv.rect(76, 228, 310, 242, C("#5d4037"))
    cv.poly([(56, 56), (150, 56), (118, 420), (56, 420)], C("#c65d57"))
    cv.poly([(330, 56), (238, 56), (270, 420), (330, 420)], C("#c65d57"))
    for x in (86, 108, 262, 288):
        cv.line(x, 70, x - 8, 405, 7, C("#a84a44"))
    # sun rays spilling in
    cv.poly([(330, 120), (760, 430), (700, 520), (330, 300)], C("#ffe9a8"), 0.20)
    cv.poly([(330, 330), (820, 640), (760, 720), (330, 470)], C("#ffe9a8"), 0.14)

    # --- bed (right, big) ---
    cv.rect(430, 300, 990, 700, C("#6d4c41"))          # headboard
    cv.rect(452, 322, 968, 678, C("#7d5a4a"))
    for x in range(500, 960, 92):
        cv.rect(x, 340, x + 14, 660, C("#6d4c41"))
    cv.rect(360, 640, 1000, 820, C("#4e6e8e"))         # mattress side
    cv.ellipse(680, 650, 330, 62, C("#f4ead8"))        # sheet top
    cv.rect(360, 640, 1000, 690, C("#f4ead8"))
    cv.poly([(360, 700), (1000, 700), (1000, 830), (360, 830)], C("#5b8a72"))
    cv.poly([(360, 700), (1000, 700), (1000, 745), (360, 745)], C("#6fa287"))
    for x in range(400, 1000, 76):
        cv.line(x, 752, x + 30, 826, 9, C("#4f7a63"))
    cv.rect(386, 820, 420, 900, C("#5d4037"))
    cv.rect(946, 820, 980, 900, C("#5d4037"))
    # pillow under cat head
    outline_ellipse(cv, 800, 618, 168, 56, C("#fff7e6"), -0.06, 6)
    cv.ellipse(800, 606, 150, 42, C("#ffffff"))

    # --- the impossibly sleepy orange cat, curled huge on the bed ---
    cat = C("#f59b3c")
    catd = C("#dd7f26")
    cream = C("#ffe3bd")
    # tail wrapped around front
    cv.curve(bez((520, 700), (560, 790), (760, 792)), 54, INK)
    cv.curve(bez((520, 700), (560, 790), (760, 792)), 42, cat)
    for t in (0.25, 0.5, 0.75):
        p = bez((520, 700), (560, 790), (760, 792))[int(t * 24)]
        cv.line(p[0] - 8, p[1] - 20, p[0] + 10, p[1] + 20, 13, catd)
    # body loaf
    outline_ellipse(cv, 690, 640, 235, 128, cat, -0.04, 8)
    cv.ellipse(690, 700, 205, 72, cream)              # belly glow
    # back stripes
    for (x, y, r) in [(560, 548, -0.5), (630, 530, -0.25), (705, 526, 0.0),
                      (780, 534, 0.3), (845, 556, 0.55)]:
        cv.curve(bez((x, y), (x + 16 * math.sin(r), y + 42),
                     (x + 30 * math.sin(r), y + 78)), 17, catd)
    # haunch + back paw
    outline_ellipse(cv, 540, 672, 92, 82, cat, 0.3, 7)
    outline_ellipse(cv, 512, 742, 62, 30, cream, 0.12, 6)
    for dx in (-30, -6, 18):
        cv.line(512 + dx, 726, 512 + dx, 752, 6, catd)
    # head resting sideways on pillow
    outline_ellipse(cv, 822, 556, 128, 104, cat, 0.10, 8)
    # ears: one up-ish, one flopped over the noise
    cv.poly([(736, 492), (724, 402), (800, 452)], INK)
    cv.poly([(742, 484), (734, 420), (788, 454)], cat)
    cv.poly([(748, 468), (744, 434), (772, 454)], C("#f6b8c1"))
    cv.poly([(884, 462), (962, 500), (896, 536)], INK)
    cv.poly([(888, 474), (942, 502), (892, 524)], catd)
    # muzzle
    cv.ellipse(866, 612, 76, 52, cream, 0.08)
    cv.poly([(846, 584), (882, 584), (864, 604)], C("#e56b7f"))   # nose
    cv.curve(bez((864, 604), (864, 622), (842, 628)), 7, INK)     # mouth
    cv.curve(bez((864, 604), (866, 624), (890, 626)), 7, INK)
    cv.ellipse(852, 640, 15, 22, C("#bfe3f2"))                    # drool
    cv.circle(852, 668, 8, C("#bfe3f2"))
    # blissfully closed eyes (curved lashes)
    cv.curve(bez((742, 548), (770, 570), (802, 550)), 11, INK)
    cv.curve(bez((852, 536), (884, 556), (914, 534)), 11, INK)
    for (x, y) in [(752, 556), (902, 544)]:
        cv.line(x, y, x - 10, y + 14, 7, INK)
    # forehead stripes
    for dx in (-34, 0, 34):
        cv.line(822 + dx, 462, 826 + dx, 500, 13, catd)
    # cheek blush + whiskers drooping
    cv.ellipse(742, 606, 30, 17, C("#f7a56b"), 0, 0.75)
    cv.ellipse(934, 590, 28, 16, C("#f7a56b"), 0, 0.75)
    for (y0, y1) in [(596, 616), (614, 646)]:
        cv.curve(bez((792, y0), (740, y0 + 8), (700, y1)), 5, C("#fff3e0"))
        cv.curve(bez((922, y0 - 12), (966, y0 - 2), (996, y1 - 22)), 5, C("#fff3e0"))
    # front paw draped over one ear: total refusal
    cv.curve(bez((700, 700), (760, 560), (880, 486)), 62, INK)
    cv.curve(bez((700, 700), (760, 560), (880, 486)), 48, cat)
    outline_ellipse(cv, 892, 482, 52, 40, cream, 0.5, 6)
    for dx in (-24, 0, 24):
        cv.line(892 + dx, 462, 896 + dx, 492, 6, catd)
    # sleep bubbles drifting up (no letters, just bubbles)
    for (x, y, r) in [(918, 420, 17), (952, 366, 25), (902, 300, 34)]:
        cv.circle(x, y, r, C("#dff3fb"), 0.85)
        cv.ring(x, y, r, 5, C("#9fd4e8"))
        cv.circle(x - r * 0.35, y - r * 0.35, r * 0.28, C("#ffffff"), 0.9)

    # --- nightstand the clock has abandoned ---
    cv.rect(96, 700, 330, 736, C("#6d4c41"))
    cv.rect(112, 736, 314, 850, C("#7d5a4a"))
    cv.rect(140, 762, 286, 812, C("#6d4c41"))
    cv.circle(213, 787, 11, C("#d9a441"))
    cv.rect(126, 850, 152, 902, C("#5d4037"))
    cv.rect(274, 850, 300, 902, C("#5d4037"))
    cv.ellipse(213, 692, 96, 15, C("#000000"), 0, 0.18)

    # --- the hopeless alarm clock, mid-leap on the bed edge ---
    cx, cy, R = 330, 470, 150
    cv.ellipse(360, 700, 130, 24, C("#000000"), 0, 0.20)   # shadow
    # legs: one kicking back, one stomping the mattress
    cv.curve(bez((272, 596), (210, 660), (168, 640)), 30, INK)
    cv.curve(bez((272, 596), (210, 660), (168, 640)), 19, C("#37474f"))
    outline_ellipse(cv, 150, 634, 44, 24, C("#c62828"), -0.35, 6)
    cv.curve(bez((392, 600), (430, 664), (420, 712)), 30, INK)
    cv.curve(bez((392, 600), (430, 664), (420, 712)), 19, C("#37474f"))
    outline_ellipse(cv, 424, 724, 50, 24, C("#c62828"), 0.08, 6)
    # motion arcs under the stomp
    for r in (52, 82):
        cv.ring(424, 724, r, 8, C("#ffffff"), 0.25, 2.2)
    # left arm waving a feather at the cat's nose
    cv.curve(bez((206, 520), (120, 470), (96, 380)), 30, INK)
    cv.curve(bez((206, 520), (120, 470), (96, 380)), 19, C("#37474f"))
    cv.circle(96, 376, 24, C("#fff7e6"))
    cv.ring(96, 376, 24, 6, INK)
    cv.curve(bez((96, 376), (70, 300), (96, 226)), 8, C("#8d6e63"))
    for i in range(7):
        t = i / 6
        bx = 96 - 26 * math.sin(t * 2.4)
        by = 366 - t * 128
        cv.ellipse(bx - 20, by, 30, 12, C("#ffffff"), -0.7 + t * 0.5)
        cv.ellipse(bx + 18, by - 6, 26, 11, C("#e3f2fd"), 0.7 - t * 0.5)
    # right arm: megaphone aimed at the cat
    cv.curve(bez((452, 500), (540, 470), (596, 512)), 30, INK)
    cv.curve(bez((452, 500), (540, 470), (596, 512)), 19, C("#37474f"))
    cv.poly([(592, 478), (706, 420), (724, 560), (600, 546)], INK)
    cv.poly([(600, 486), (698, 434), (714, 548), (606, 538)], C("#ef5350"))
    cv.ellipse(706, 490, 22, 64, INK, -0.06)
    cv.ellipse(706, 490, 14, 54, C("#b71c1c"), -0.06)
    cv.rect(578, 492, 604, 534, C("#37474f"))
    # sound blast arcs from megaphone to cat
    for r in (58, 102, 146):
        cv.ring(716, 490, r, 11, C("#ffd54f"), -0.62, 0.62)
    # bells, ringing themselves ragged
    for (bx, by, rot) in [(222, 322, -0.65), (442, 322, 0.65)]:
        cv.line(cx, cy - R + 18, bx, by + 26, 16, INK)
        outline_ellipse(cv, bx, by, 72, 46, C("#f9a825"), rot, 7)
        cv.ellipse(bx - 18, by - 14, 30, 15, C("#ffecb3"), rot)
        cv.circle(bx + (58 if rot > 0 else -58), by + 34, 17, C("#c62828"))
        cv.ring(bx + (58 if rot > 0 else -58), by + 34, 17, 6, INK)
    # hammer between bells, blurred with effort
    for dx in (-26, 0, 26):
        cv.line(cx + dx, cy - R - 8, cx + dx * 1.7, cy - R - 74, 13,
                C("#90a4ae") if dx else INK)
    cv.circle(cx, cy - R - 82, 21, C("#c62828"))
    cv.ring(cx, cy - R - 82, 21, 6, INK)
    # ringing motion arcs around bells
    for (bx, by) in [(222, 322), (442, 322)]:
        for r in (96, 130):
            cv.ring(bx, by, r, 9, C("#ffffff"),
                    math.pi * 0.95, math.pi * 1.75)
    # body
    outline_ellipse(cv, cx, cy, R, R, C("#c62828"), 0, 9)
    cv.circle(cx, cy, R - 26, C("#fff8e1"))
    cv.ring(cx, cy, R - 26, 6, INK)
    # tick marks only -- no numerals, no text
    for i in range(12):
        a = i * math.tau / 12
        big = i % 3 == 0
        r0 = R - (58 if big else 48)
        cv.line(cx + r0 * math.sin(a), cy - r0 * math.cos(a),
                cx + (R - 36) * math.sin(a), cy - (R - 36) * math.cos(a),
                11 if big else 6, INK)
    # hands at seven, trembling double
    for off, col in [(7, C("#b0bec5")), (0, INK)]:
        cv.line(cx + off, cy, cx + 44 + off, cy - 74, 15, col)     # hour ~7
        cv.line(cx + off, cy, cx - 6 + off, cy - 104, 11, col)     # minute 12
    cv.circle(cx, cy, 15, C("#c62828"))
    cv.ring(cx, cy, 15, 5, INK)
    # frantic face on the lower half of the dial
    cv.circle(cx - 52, cy + 52, 27, C("#ffffff"))                  # bulging eyes
    cv.circle(cx + 52, cy + 52, 27, C("#ffffff"))
    cv.ring(cx - 52, cy + 52, 27, 6, INK)
    cv.ring(cx + 52, cy + 52, 27, 6, INK)
    cv.circle(cx - 40, cy + 46, 10, INK)                           # pupils -> cat
    cv.circle(cx + 64, cy + 46, 10, INK)
    cv.curve(bez((cx - 82, cy + 14), (cx - 52, cy + 2), (cx - 24, cy + 18)), 10, INK)
    cv.curve(bez((cx + 24, cy + 18), (cx + 52, cy + 2), (cx + 82, cy + 14)), 10, INK)
    cv.ellipse(cx, cy + 112, 34, 26, C("#7f1d1d"))                 # shouting mouth
    cv.ellipse(cx, cy + 124, 22, 13, C("#ef9a9a"))
    cv.ring(cx, cy + 112, 32, 6, INK)
    # sweat flying off
    for (x, y, r) in [(150, 420, 15), (128, 500, 12), (512, 396, 14),
                      (540, 452, 11), (196, 268, 12), (478, 262, 13)]:
        cv.poly([(x, y - r * 1.7), (x + r, y + r * 0.6), (x - r, y + r * 0.6)],
                C("#81d4fa"))
        cv.circle(x, y + r * 0.35, r * 0.82, C("#81d4fa"))
    # springs / effort stars
    for (x, y) in [(112, 596), (560, 330), (604, 618)]:
        for k in range(4):
            a = k * math.pi / 4
            cv.line(x - 20 * math.cos(a), y - 20 * math.sin(a),
                    x + 20 * math.cos(a), y + 20 * math.sin(a), 8, C("#ffd54f"))
    return cv


def encode_png(cv):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += cv.px[i]
                    acc[1] += cv.px[i + 1]
                    acc[2] += cv.px[i + 2]
            raw += bytes((acc[0] // 4, acc[1] // 4, acc[2] // 4))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(out_dir):
        path = os.path.join(out_dir, name)
        if os.path.isfile(path):
            os.remove(path)
    data = encode_png(draw())
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(data) <= 1024 * 1024, len(data)
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
