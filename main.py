#!/usr/bin/env python3
"""The Penguin on the Night Shift at the Tiny Lighthouse.

Pure standard library. Draws one warm, funny night scene and writes
entry.png into $MAKEFUN_OUTPUT_DIR (default /output).
No text is drawn in the picture.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024

# RGB framebuffer, one bytearray per row for easy blending.
pixels = [bytearray(W * 3) for _ in range(H)]


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H and alpha > 0:
        row = pixels[y]
        i = x * 3
        if alpha >= 1.0:
            row[i], row[i + 1], row[i + 2] = color
        else:
            inv = 1.0 - alpha
            row[i] = clamp(row[i] * inv + color[0] * alpha)
            row[i + 1] = clamp(row[i + 1] * inv + color[1] * alpha)
            row[i + 2] = clamp(row[i + 2] * inv + color[2] * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        for x in range(max(0, int(x0)), min(W, int(x1))):
            blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < H:
            continue
        t = (y - cy) / ry if ry else 0
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(max(0.0, 1.0 - t * t))
        for x in range(int(cx - half), int(cx + half) + 1):
            blend(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                blend(x, y, color, alpha)


def rounded_rect(x0, y0, x1, y1, r, color, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color, alpha)


def thick_line(x1, y1, x2, y2, width, color, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
    for s in range(steps + 1):
        t = s / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color, alpha)


def ring(cx, cy, r, width, color, alpha=1.0):
    for y in range(int(cy - r - width), int(cy + r + width) + 1):
        for x in range(int(cx - r - width), int(cx + r + width) + 1):
            if abs(math.hypot(x - cx, y - cy) - r) <= width / 2:
                blend(x, y, color, alpha)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(row) for row in pixels)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def lerp(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_sky_and_sea():
    # Deep indigo sky melting into a teal horizon, then dark sea.
    top, mid, horizon = (16, 24, 68), (35, 55, 115), (72, 110, 145)
    for y in range(700):
        t = y / 700
        col = lerp(top, mid, t * 1.6) if t < 0.62 else lerp(mid, horizon, (t - 0.62) / 0.38)
        rect(0, y, W, y + 1, col)
    sea_top, sea_bot = (24, 72, 105), (10, 38, 70)
    for y in range(700, H):
        rect(0, y, W, y + 1, lerp(sea_top, sea_bot, (y - 700) / 324))
    # Deterministic stars (simple LCG, no random module state).
    seed = 20261227
    for _ in range(210):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % W
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = seed % 620
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        r = 1.2 + (seed % 3)
        circle(x, y, r, (255, 246, 205), 0.55 + (seed % 40) / 100)
        if seed % 17 == 0:  # a few sparkly plus-stars
            thick_line(x - 9, y, x + 9, y, 2.5, (255, 250, 215), 0.8)
            thick_line(x, y - 9, x, y + 9, 2.5, (255, 250, 215), 0.8)
    # Sleepy crescent moon, top right, with a closed-eye curve.
    for r, a in ((92, 0.10), (72, 0.14)):
        circle(858, 138, r, (255, 238, 175), a)
    circle(858, 138, 58, (255, 240, 190))
    circle(890, 118, 50, (28, 42, 92))
    # Rolling wave crests across the sea.
    for row, (wy, amp, col, alpha) in enumerate([
            (735, 7, (120, 190, 215), 0.45), (790, 9, (105, 175, 205), 0.5),
            (855, 11, (90, 160, 195), 0.55), (930, 13, (80, 150, 190), 0.6),
            (990, 12, (70, 140, 180), 0.55)]):
        for x in range(0, W, 4):
            y = wy + amp * math.sin((x + row * 90) / 68.0)
            circle(x, y, 3.2, col, alpha)
    # Moon glitter path on the water.
    for i in range(46):
        y = 715 + i * 6.5
        spread = 18 + i * 1.7
        x = 858 + math.sin(i * 2.3) * spread * 0.55
        thick_line(x - spread * 0.32, y, x + spread * 0.32, y, 3,
                   (255, 236, 175), 0.34)


def draw_island():
    # Chunky rocky island the tiny lighthouse stands on.
    polygon([(190, 1024), (235, 845), (330, 770), (470, 735),
             (620, 748), (720, 815), (770, 1024)], (62, 58, 78))
    polygon([(235, 845), (330, 770), (470, 735), (520, 790),
             (420, 880), (300, 940), (250, 1024), (190, 1024)], (78, 72, 92))
    polygon([(620, 748), (720, 815), (770, 1024), (610, 1024),
             (575, 850)], (50, 46, 66))
    # Snowy / pale cap where the penguin works.
    ellipse(478, 748, 235, 42, (225, 236, 245))
    ellipse(478, 738, 205, 34, (242, 248, 252))
    # A few faceted boulders and foam at the waterline.
    for cx, cy, rx, ry, col in ((285, 880, 58, 34, (88, 82, 104)),
                                (665, 900, 70, 40, (84, 78, 100)),
                                (470, 965, 90, 44, (72, 66, 88))):
        ellipse(cx, cy, rx, ry, col)
        ellipse(cx - rx * 0.25, cy - ry * 0.3, rx * 0.45, ry * 0.4,
                (112, 104, 126), 0.8)
    for x in range(150, 830, 26):
        y = 1002 + 8 * math.sin(x / 55.0)
        ellipse(x, y, 24, 7, (205, 235, 245), 0.55)


def draw_lighthouse():
    # Light beams first, so the tower sits crisply on top of them.
    lamp = (512, 252)
    polygon([lamp, (30, 120), (30, 400)], (255, 224, 130), 0.20)
    polygon([lamp, (994, 105), (994, 415)], (255, 224, 130), 0.20)
    polygon([lamp, (60, 175), (60, 345)], (255, 236, 160), 0.22)
    polygon([lamp, (964, 165), (964, 360)], (255, 236, 160), 0.22)
    for r, a in ((150, 0.10), (105, 0.14), (68, 0.20)):
        circle(lamp[0], lamp[1], r, (255, 226, 140), a)
    # Tapered tower with bold red / cream stripes (clipped by hand).
    # Tower spans y 300..745, half-width 78 at base, 52 at top.
    stripes = [(300, 385, (214, 64, 62)), (385, 470, (248, 240, 222)),
               (470, 555, (214, 64, 62)), (555, 640, (248, 240, 222)),
               (640, 745, (214, 64, 62))]
    for y0, y1, col in stripes:
        for y in range(y0, y1):
            t = (y - 300) / 445
            half = 52 + 26 * t
            rect(512 - half, y, 512 + half, y + 1, col)
            # Soft shading on the right flank.
            rect(512 + half * 0.45, y, 512 + half, y + 1, (40, 30, 60), 0.16)
            rect(512 - half, y, 512 - half + 7, y + 1, (255, 255, 255), 0.20)
    # Gallery deck + railing under the lamp room.
    rounded_rect(428, 292, 596, 318, 10, (44, 48, 74))
    for x in range(440, 592, 19):
        thick_line(x, 292, x, 268, 5, (44, 48, 74))
    thick_line(434, 270, 590, 270, 6, (44, 48, 74))
    # Lamp room: glowing glass, mullions, bright core, little roof.
    rounded_rect(458, 196, 566, 296, 12, (255, 205, 92))
    rounded_rect(470, 208, 554, 284, 10, (255, 226, 140))
    circle(512, 252, 34, (255, 250, 220))
    circle(512, 252, 19, (255, 255, 245))
    for x in (458, 485, 512, 539, 566):
        thick_line(x, 198, x, 294, 7, (44, 48, 74))
    thick_line(458, 196, 566, 196, 9, (44, 48, 74))
    thick_line(458, 294, 566, 294, 9, (44, 48, 74))
    polygon([(438, 200), (586, 200), (512, 128)], (44, 48, 74))
    polygon([(438, 200), (512, 128), (512, 200)], (66, 72, 104))
    circle(512, 124, 13, (214, 64, 62))
    # Warm round window + arched door with a glowing porthole.
    circle(512, 512, 27, (44, 48, 74))
    circle(512, 512, 20, (255, 214, 110))
    thick_line(492, 512, 532, 512, 5, (44, 48, 74))
    thick_line(512, 492, 512, 532, 5, (44, 48, 74))
    rounded_rect(476, 648, 548, 748, 34, (44, 48, 74))
    rounded_rect(486, 658, 538, 748, 26, (96, 58, 48))
    circle(512, 690, 14, (255, 214, 110))
    circle(530, 716, 5, (255, 214, 110))
    # Stone step and a coil of rope by the door.
    ellipse(512, 752, 62, 14, (120, 112, 132))
    ring(610, 728, 24, 9, (196, 160, 105))
    ring(610, 728, 12, 7, (176, 140, 88))


def draw_penguin():
    # Big foreground penguin left of the tower, on the snowy cap.
    # Cable from its hand-crank generator up to the lamp room first.
    pts = [(392, 690), (452, 620), (470, 500), (478, 380), (492, 300)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        thick_line(x1, y1, x2, y2, 7, (30, 30, 48))
    for x, y in ((452, 620), (470, 500), (478, 380)):
        circle(x, y, 8, (255, 205, 92))  # little glowing cable bulbs
    # Generator box with a crank the penguin is turning.
    rounded_rect(348, 672, 448, 756, 16, (70, 90, 110))
    rounded_rect(362, 686, 434, 742, 12, (92, 116, 138))
    circle(398, 714, 24, (44, 48, 74))
    circle(398, 714, 15, (255, 205, 92))
    thick_line(398, 714, 438, 682, 11, (44, 48, 74))
    circle(442, 678, 13, (214, 64, 62))
    # Feet, body, belly.
    ellipse(268, 762, 46, 17, (245, 150, 55))
    ellipse(352, 762, 46, 17, (245, 150, 55))
    ellipse(310, 610, 118, 162, (34, 40, 66))
    ellipse(310, 638, 80, 122, (250, 248, 242))
    ellipse(272, 560, 52, 96, (58, 66, 96), 0.55)  # rim light
    # Left flipper raised in a tired wave to the boats.
    polygon([(212, 560), (150, 470), (178, 448), (238, 535)], (34, 40, 66))
    ellipse(166, 458, 24, 34, (34, 40, 66))
    # Right flipper reaching to the crank handle.
    polygon([(398, 585), (452, 662), (428, 684), (372, 622)], (34, 40, 66))
    ellipse(440, 674, 22, 17, (34, 40, 66))
    # Face: white patches, half-mast sleepy eyes, orange beak, blush.
    ellipse(310, 492, 76, 66, (250, 248, 242))
    ellipse(276, 488, 17, 22, (30, 32, 48))
    ellipse(344, 488, 17, 22, (30, 32, 48))
    rect(256, 470, 296, 492, (250, 248, 242))   # heavy eyelids
    rect(324, 470, 364, 492, (250, 248, 242))
    thick_line(258, 492, 294, 492, 6, (30, 32, 48))
    thick_line(326, 492, 362, 492, 6, (30, 32, 48))
    polygon([(288, 512), (332, 512), (310, 540)], (245, 150, 55))
    ellipse(250, 522, 18, 11, (248, 165, 165), 0.75)
    ellipse(370, 522, 18, 11, (248, 165, 165), 0.75)
    # Floppy nightcap with pompom, tipped sideways.
    polygon([(238, 452), (382, 452), (340, 372), (268, 388)], (214, 64, 62))
    polygon([(340, 372), (268, 388), (205, 420), (228, 452)], (190, 50, 52))
    rounded_rect(232, 438, 388, 470, 15, (248, 240, 222))
    circle(214, 432, 24, (248, 240, 222))
    circle(310, 410, 10, (255, 226, 140))
    circle(272, 428, 7, (255, 226, 140))
    # Striped scarf, tail fluttering in the sea breeze.
    rounded_rect(232, 540, 388, 582, 20, (38, 150, 160))
    for x in range(252, 382, 34):
        rect(x, 542, x + 15, 580, (255, 205, 92))
    polygon([(372, 566), (452, 596), (438, 636), (366, 606)], (38, 150, 160))
    polygon([(404, 580), (426, 588), (418, 620), (398, 610)], (255, 205, 92))
    for i in range(4):
        thick_line(438 + i * 2, 600 + i * 9, 462, 606 + i * 9, 5, (38, 150, 160))
    # Steaming mug tucked against the belly (drawn over scarf bottom).
    rounded_rect(268, 612, 340, 678, 14, (214, 64, 62))
    ring(348, 645, 20, 10, (214, 64, 62))
    ellipse(304, 614, 34, 9, (120, 72, 44))
    for dx in (-18, 2, 20):
        for s in range(26):
            t = s / 25
            circle(304 + dx + 9 * math.sin(t * 5.2), 600 - t * 52,
                   4.5, (235, 245, 250), 0.65 * (1 - t * 0.6))
    ellipse(262, 648, 20, 30, (34, 40, 66))  # flipper hugging the mug
    # One drowsy bubble drifting from the beak.
    for cx, cy, r in ((368, 548, 9), (392, 522, 14), (424, 488, 20)):
        ring(cx, cy, r, 4, (205, 230, 250), 0.85)


def draw_boat(cx, cy, scale, hull, sail, flip=1):
    # A drowsy little boat: droopy sail, closed-eye curve, sleep bubbles.
    s = scale
    ellipse(cx, cy + 52 * s, 105 * s, 16 * s, (160, 215, 235), 0.45)
    polygon([(cx - 92 * s, cy), (cx + 92 * s, cy),
             (cx + 58 * s, cy + 52 * s), (cx - 58 * s, cy + 52 * s)], hull)
    rect(cx - 92 * s, cy - 10 * s, cx + 92 * s, cy + 4 * s, (248, 240, 222))
    thick_line(cx, cy - 8 * s, cx, cy - 150 * s, 9 * s, (96, 64, 44))
    # Sail billowing toward the lighthouse light.
    polygon([(cx + 6 * s * flip, cy - 146 * s),
             (cx + 78 * s * flip, cy - 66 * s),
             (cx + 6 * s * flip, cy - 22 * s)], sail)
    polygon([(cx - 6 * s * flip, cy - 128 * s),
             (cx - 52 * s * flip, cy - 70 * s),
             (cx - 6 * s * flip, cy - 24 * s)], (248, 240, 222))
    circle(cx + 34 * s * flip, cy - 82 * s, 13 * s, (255, 205, 92), 0.9)
    # Closed eye + tiny smile on the hull: the boat itself is asleep.
    for t in range(21):
        a = math.pi * t / 20
        circle(cx - 30 * s + 30 * s * math.cos(a) * -1,
               cy + 20 * s + 10 * s * math.sin(a), 3.4 * s, (30, 32, 48))
    circle(cx + 38 * s, cy + 24 * s, 9 * s, (255, 214, 110))
    ring(cx + 38 * s, cy + 24 * s, 9 * s, 4 * s, (44, 48, 74))
    # Sleep bubbles rising from the masthead (shapes only, no letters).
    for dx, dy, r in ((58, -168, 10), (84, -196, 15), (118, -232, 21)):
        ring(cx + dx * s * flip, cy + dy * s, r * s, 4.5 * s,
             (205, 230, 250), 0.9)
    # Warm lantern glow at the bow.
    circle(cx + 84 * s * flip, cy - 26 * s, 26 * s, (255, 214, 110), 0.22)
    circle(cx + 84 * s * flip, cy - 26 * s, 10 * s, (255, 226, 140))


def draw_scene():
    draw_sky_and_sea()
    draw_boat(128, 806, 0.82, (150, 72, 66), (248, 240, 222), flip=1)
    draw_boat(892, 842, 0.95, (52, 110, 130), (255, 214, 150), flip=-1)
    draw_island()
    draw_lighthouse()
    draw_penguin()
    # Foreground foam sparkles to finish the waterline.
    for x in range(36, W, 64):
        y = 958 + 16 * math.sin(x / 80.0)
        ellipse(x, y, 26, 6, (190, 225, 242), 0.35)
def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw_scene()
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
