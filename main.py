#!/usr/bin/env python3
"""Deny Everything: a cat caught on the keyboard, drawn procedurally.

Stdlib only, fully deterministic: renders at 2x and box-downsamples to a
1024x1024 PNG at /output/entry.png (or ./entry.png when /output is absent).
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
SW = W * SS
buf = bytearray(SW * SW * 3)


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


INK = C("2b1a12")
WALL_TOP = C("173a4d")
WALL_BOT = C("0d2233")
GLOW = C("bfe8ff")
SCREEN = C("e8fbff")
SCREEN_LINE = C("7fc7e8")
BEZEL = C("1c2733")
DESK = C("5a3a26")
DESK_D = C("412818")
ORANGE = C("f59a3c")
ORANGE_D = C("d97a24")
CREAM = C("fff1dc")
PINK = C("ff9db0")
NOSE = C("e85d75")
KEY = C("e9eef5")
KEY_D = C("b9c6d6")
KB = C("2e3d52")
KB_D = C("1d2939")
YELLOW = C("ffd94d")
RED = C("ff5964")
WHITE = C("ffffff")
GREEN = C("57d977")


def px(x, y, col):
    if 0 <= x < SW and 0 <= y < SW:
        i = (y * SW + x) * 3
        buf[i:i + 3] = bytes(col)


def span(y, x0, x1, col):
    y = int(round(y)); x0 = int(round(x0)); x1 = int(round(x1))
    if y < 0 or y >= SW:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, x * SS, (x + w) * SS - 1, col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    if rot == 0.0:
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            span(yy, cx - dx, cx + dx, col)
    else:
        ca, sa = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        for yy in range(int(cy - exty), int(cy + exty) + 1):
            for xx in range(int(cx - ext), int(cx + ext) + 1):
                dx, dy = xx - cx, yy - cy
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                if u * u + v * v <= 1:
                    px(xx, yy, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def ring(cx, cy, rx, ry, thick, col, rot=0.0, a0=0.0, a1=math.tau):
    steps = max(24, int(max(rx, ry) * 2))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        x = cx + rx * math.cos(a)
        y = cy + ry * math.sin(a)
        if rot:
            dx, dy = x - cx, y - cy
            x = cx + dx * math.cos(rot) - dy * math.sin(rot)
            y = cy + dx * math.sin(rot) + dy * math.cos(rot)
        circle(x, y, thick / 2, col)


def poly(points, col):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, nodes[i], nodes[i + 1], col)


def line(x1, y1, x2, y2, thick, col):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick / 2, col)


def curve(points, thick, col):
    # Catmull-Rom through points
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i:i + 4]
        for j in range(41):
            t = j / 40
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t ** 3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t ** 3)
            circle(x, y, thick / 2, col)


def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)


def outlined_ellipse(cx, cy, rx, ry, fill, ow=7, rot=0.0):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


# 5x7 bitmap font (rows top to bottom, '#' = ink)
FONT = {
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    'D': ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    'J': ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'X': ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    ';': [".....", "..#..", "..#..", ".....", "..#..", "..#..", ".#..."],
    ' ': ["....."] * 7,
}


def text(x, y, s, scale, col, tracking=1):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for row, linebits in enumerate(glyph):
            for col_i, bit in enumerate(linebits):
                if bit == '#':
                    rect(cx + col_i * scale, y + row * scale, scale, scale, col)
        cx += (5 + tracking) * scale
    return cx - x


def text_w(s, scale, tracking=1):
    return len(s) * (5 + tracking) * scale - tracking * scale


def background():
    for yy in range(SW):
        t = yy / SW
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        span(yy, 0, SW - 1, col)
    # desk
    rect(0, 842, W, H - 842, DESK)
    rect(0, 842, W, 10, DESK_D)
    for x in range(40, W, 170):
        line(x, 900, x + 90, 900, 5, DESK_D)
        line(x + 30, 962, x + 130, 962, 5, DESK_D)


def monitor():
    # glow halo behind the monitor
    ellipse(512, 300, 500, 300, C("24506b"))
    # stand (mostly hidden behind cat / keyboard)
    poly([(462, 560), (562, 560), (600, 700), (424, 700)], BEZEL)
    # bezel + screen
    rrect(52, 40, 920, 545, 34, INK)
    rrect(64, 52, 896, 521, 26, BEZEL)
    rrect(88, 76, 848, 453, 16, SCREEN)
    # window dots
    circle(828, 112, 13, RED)
    circle(868, 112, 13, YELLOW)
    circle(908, 112, 13, GREEN)
    rect(88, 140, 848, 6, SCREEN_LINE)
    # the gibberish it just typed, huge and glowing
    ink = C("14507a")
    text(118, 162, "ASDFGHJKL;;;;", 10, ink)
    text(118, 248, "QWERTYUIOP!!!", 10, C("c23b4e"))
    text(118, 334, "ZXCVBNM ASDF", 10, ink)
    # blinking cursor block after the last line
    rect(118 + text_w("ZXCVBNM ASDF", 10) + 12, 334, 30, 70, C("14507a"))
    # faint scanlines
    for y in range(150, 529, 26):
        rect(88, y, 848, 3, C("d3f2ff"))


def keyboard():
    # board, slight trapezoid for a close-up desk feel
    poly([(36, 996), (988, 996), (918, 716), (106, 716)], INK)
    poly([(52, 982), (972, 982), (906, 730), (118, 730)], KB)
    rows = [
        ("QWERTYUIOP", 748, 52),
        ("ASDFGHJKL;", 812, 56),
        ("ZXCVBNM", 876, 60),
    ]
    for label, y, kh in rows:
        n = len(label)
        # board narrows toward the back: interpolate left/right edges
        t = (y - 730) / 252
        left = 118 + (52 - 118) * t + 26
        right = 906 + (972 - 906) * t - 26
        kw = (right - left) / n
        for i, ch in enumerate(label):
            x = left + i * kw
            pressed = (ch == 'J')  # the guilty key, under the paw
            rrect(x + 4, y + (8 if pressed else 0), kw - 8, kh, 10, INK)
            rrect(x + 7, y + 3 + (8 if pressed else 0), kw - 14, kh - 8, 8,
                  YELLOW if pressed else KEY)
            text(x + kw / 2 - 10, y + 12 + (8 if pressed else 0), ch, 4,
                 C("8a5a00") if pressed else C("51657c"))
    # spacebar row
    rrect(300, 942, 424, 34, 10, INK)
    rrect(306, 945, 412, 27, 8, KEY_D)


def tail():
    curve([(742, 830), (880, 850), (940, 760), (905, 655)], 74, INK)
    curve([(742, 830), (880, 850), (940, 760), (905, 655)], 56, ORANGE)
    # tail stripes + cream tip
    line(902, 700, 938, 688, 20, ORANGE_D)
    line(918, 762, 950, 742, 20, ORANGE_D)
    circle(905, 655, 27, CREAM)


def cat_body():
    # body sitting squarely ON the keyboard
    outlined_ellipse(500, 792, 238, 178, ORANGE, 8)
    # cream belly
    ellipse(500, 828, 132, 118, CREAM)
    # haunches / hind paws splayed on the keys
    outlined_ellipse(282, 912, 98, 54, ORANGE, 7, rot=0.25)
    outlined_ellipse(722, 912, 98, 54, ORANGE, 7, rot=-0.25)
    for sx in (-1, 1):
        for toe in (-34, 0, 34):
            line(500 + sx * 220 + toe, 880, 500 + sx * 220 + toe, 906, 7, INK)


def raised_paw():
    # left paw thrown up: "wasn't me!" denial gesture
    curve([(322, 722), (212, 630), (168, 528)], 96, INK)
    curve([(322, 722), (212, 630), (168, 528)], 76, ORANGE)
    outlined_ellipse(162, 486, 62, 74, CREAM, 7, rot=-0.2)
    # toe beans facing the viewer
    ellipse(162, 508, 30, 24, PINK)
    for dx, dy in ((-38, -38), (-13, -52), (14, -52), (39, -36)):
        ellipse(162 + dx, 486 + dy, 13, 17, PINK)


def guilty_paw():
    # right leg planted straight down, paw still mashing the F key
    curve([(648, 716), (646, 796), (636, 852)], 100, INK)
    curve([(648, 716), (646, 796), (636, 852)], 80, ORANGE)
    # glow where the key is being pressed
    ellipse(630, 884, 105, 40, YELLOW)
    outlined_ellipse(630, 868, 82, 52, CREAM, 7)
    for toe in (-42, -14, 14, 42):
        line(630 + toe, 838, 630 + toe, 868, 7, INK)
    # little impact starbursts around the pressed key
    for ang in (-2.6, -1.9, -0.5, 0.2):
        x1 = 630 + 118 * math.cos(ang)
        y1 = 868 + 62 * math.sin(ang)
        line(x1, y1, 630 + 158 * math.cos(ang), 868 + 88 * math.sin(ang),
             11, YELLOW)


def cat_head():
    # ears
    for sx, tipx in ((-1, 300), (1, 700)):
        base = 500 + sx * 150
        poly([(base - sx * 105, 452), (tipx, 222), (base + sx * 112, 410)], INK)
        poly([(base - sx * 84, 438), (tipx + sx * 6, 256),
              (base + sx * 90, 404)], ORANGE)
        poly([(base - sx * 44, 416), (tipx + sx * 12, 302),
              (base + sx * 48, 396)], PINK)
    # head
    outlined_ellipse(500, 522, 256, 208, ORANGE, 8)
    # forehead tabby stripes
    for dx, tilt in ((-92, -16), (-34, -5), (34, 5), (92, 16)):
        line(500 + dx, 330, 500 + dx + tilt, 394, 20, ORANGE_D)
    # cheek stripes
    for sx in (-1, 1):
        line(500 + sx * 228, 536, 500 + sx * 172, 550, 17, ORANGE_D)
        line(500 + sx * 220, 596, 500 + sx * 168, 596, 17, ORANGE_D)
    # cream muzzle
    ellipse(500, 628, 150, 92, CREAM)
    # blush
    ellipse(342, 608, 42, 23, PINK)
    ellipse(658, 608, 42, 23, PINK)

    # wide innocent eyes, pupils darting sideways toward the screen text
    for sx in (-1, 1):
        ex = 500 + sx * 108
        outlined_ellipse(ex, 502, 56, 68, WHITE, 7)
        circle(ex + 27, 482, 27, INK)          # pupil glancing up-right
        circle(ex + 37, 471, 9, WHITE)        # catchlight
        circle(ex + 16, 495, 5, WHITE)
        # raised, pleading brows
        curve([(ex - 52, 420), (ex, 394), (ex + 52, 414)], 14, INK)
    # nose + tiny flat "who, me?" mouth
    poly([(479, 592), (521, 592), (500, 616)], NOSE)
    line(500, 616, 500, 632, 8, INK)
    curve([(500, 632), (478, 648), (456, 638)], 9, INK)
    curve([(500, 632), (522, 648), (544, 638)], 9, INK)
    # whiskers, stiff with alarm
    for sx in (-1, 1):
        for dy, tilt in ((-26, -34), (2, -4), (30, 28)):
            line(500 + sx * 134, 612 + dy, 500 + sx * 300, 612 + dy + tilt,
                 7, C("8a6a4a"))


def halo_and_sweat():
    # tilted halo: the innocence act, slipping
    ring(512, 238, 118, 32, 28, INK, rot=-0.16)
    ring(512, 238, 118, 32, 18, YELLOW, rot=-0.16)
    # sweat drops flying off
    for x, y, s in ((208, 386, 1.0), (798, 372, 1.15), (842, 478, 0.8)):
        circle(x, y + 14 * s, 21 * s, INK)
        poly([(x, y - 38 * s), (x - 19 * s, y + 14 * s),
              (x + 19 * s, y + 14 * s)], INK)
        circle(x, y + 14 * s, 15 * s, GLOW)
        poly([(x, y - 28 * s), (x - 13 * s, y + 12 * s),
              (x + 13 * s, y + 12 * s)], GLOW)


def speech():
    # bubble top-left, tail pointing at the cat
    poly([(318, 148), (368, 292), (252, 178)], INK)
    poly([(314, 152), (356, 272), (264, 180)], WHITE)
    rrect(20, 22, 456, 140, 42, INK)
    rrect(28, 30, 440, 124, 36, WHITE)
    s = "WASN'T ME!"
    text(28 + (440 - text_w(s, 7)) / 2, 58, s, 7, INK)


def scene():
    background()
    monitor()
    tail()
    keyboard()
    cat_body()
    raised_paw()
    guilty_paw()
    # the J keycap, popped clean off by the mash
    line(742, 806, 776, 772, 8, YELLOW)
    line(762, 826, 802, 800, 8, YELLOW)
    rrect(788, 716, 64, 56, 12, INK)
    rrect(794, 722, 52, 44, 9, YELLOW)
    text(810, 730, "J", 4, C("8a5a00"))
    cat_head()
    halo_and_sweat()
    speech()


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += buf[i]; acc[1] += buf[i + 1]; acc[2] += buf[i + 2]
            j = (y * W + x) * 3
            n = SS * SS
            out[j] = acc[0] // n; out[j + 1] = acc[1] // n; out[j + 2] = acc[2] // n
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    scene()
    data = png_bytes(downsample())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if os.path.isdir("/output") else ".")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print(f"wrote {path} {len(data)} bytes {W}x{H}")


if __name__ == "__main__":
    main()
