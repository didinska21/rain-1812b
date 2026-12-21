#!/usr/bin/env python3
"""Split-sky betrayal: sun on the left, one smug storm cloud parked only
over the fresh laundry, the exact second the first fat drops fall.
100% stdlib, deterministic, writes /output/entry.png (1024x1024)."""
import math, os, struct, zlib

S = 2                      # supersample factor, downsampled at the end
W = H = 1024
buf = bytearray(W * S * H * S * 3)

def px(x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < W * S and 0 <= y < H * S:
        i = (y * W * S + x) * 3
        buf[i:i+3] = bytes(c)

def blend(x, y, c, a):
    x, y = int(x), int(y)
    if 0 <= x < W * S and 0 <= y < H * S:
        i = (y * W * S + x) * 3
        for k in range(3):
            buf[i+k] = int(buf[i+k] * (1 - a) + c[k] * a)

def rect(x0, y0, x1, y1, c):
    for y in range(int(y0*S), int(y1*S)):
        base = y * W * S * 3
        row = bytes(c) * (int(x1*S) - int(x0*S))
        buf[base+int(x0*S)*3: base+int(x1*S)*3] = row

def ellipse(cx, cy, rx, ry, c, a=1.0):
    for y in range(int((cy-ry)*S), int((cy+ry)*S)+1):
        t = ((y/S - cy) / ry) ** 2
        if t > 1: continue
        dx = rx * math.sqrt(1 - t)
        if a >= 1:
            rect(cx-dx, y/S, cx+dx, y/S + 1/S, c)
        else:
            for x in range(int((cx-dx)*S), int((cx+dx)*S)+1):
                blend(x, y, c, a)

def circle(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, c, a)

def poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    for yi in range(int(min(ys)*S), int(max(ys)*S)+1):
        y = yi / S
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            if a >= 1:
                rect(xs[i], y, xs[i+1], y + 1/S, c)
            else:
                for x in range(int(xs[i]*S), int(xs[i+1]*S)+1):
                    blend(x, yi, c, a)

def line(x1, y1, x2, y2, w, c):
    steps = max(2, int(math.hypot(x2-x1, y2-y1) * S))
    for i in range(steps+1):
        t = i / steps
        circle(x1 + (x2-x1)*t, y1 + (y2-y1)*t, w/2, c)

def stroke(pts, w, c, close=True):
    n = len(pts)
    rng = range(n) if close else range(n-1)
    for i in rng:
        line(*pts[i], *pts[(i+1) % n], w, c)

def arc(cx, cy, r, a0, a1, w, c, ry=None):
    ry = ry or r
    steps = 90
    prev = None
    for i in range(steps+1):
        t = a0 + (a1-a0) * i/steps
        p = (cx + r*math.cos(t), cy + ry*math.sin(t))
        if prev: line(*prev, *p, w, c)
        prev = p

# palette
INK   = (38, 42, 74)
SKIN  = (255, 196, 150); SKIN_D = (238, 164, 116)
HAIR  = (74, 44, 32)
WHITE = (255, 255, 252)
DROP  = (66, 165, 245); DROP_L = (168, 224, 255)

# ---------- sky: sunny left, storm right, hard diagonal split ----------
for y in range(H):
    for x in range(0, W, 4):
        # boundary drifts right as it descends
        edge = 470 + (y - 0) * 0.10
        t = y / 700
        sun_c = (96+70*t, 196+34*t, 248-10*t)
        stm_c = (86+40*t, 116+44*t, 152+40*t)
        f = min(1.0, max(0.0, (x - (edge-70)) / 140))
        f = f*f*(3-2*f)
        c = tuple(int(sun_c[k]*(1-f) + stm_c[k]*f) for k in range(3))
        rect(x, y, x+4, y+1, c)

# sun rays + smiling sun (top-left, oblivious)
for k in range(12):
    a = k * math.pi / 6 + 0.2
    line(168+128*math.cos(a), 158+128*math.sin(a),
         168+168*math.cos(a), 158+168*math.sin(a), 17, (255, 196, 40))
circle(168, 158, 122, INK); circle(168, 158, 114, (255, 214, 64))
ellipse(126, 112, 52, 34, (255, 236, 150), 0.8)      # sun top-light
ellipse(128, 196, 30, 18, (255, 160, 90))          # cheeks
ellipse(212, 196, 30, 18, (255, 160, 90))
arc(128, 142, 22, math.pi*1.08, math.pi*1.92, 9, INK)   # happy closed eyes
arc(212, 142, 22, math.pi*1.08, math.pi*1.92, 9, INK)
arc(170, 172, 42, math.pi*0.12, math.pi*0.88, 10, INK)   # big grin
# little white clouds on the sunny side + birds
for (cx, cy, r) in [(360, 110, 42), (405, 122, 34), (322, 126, 30)]:
    circle(cx, cy, r, WHITE)
rect(318, 112, 442, 140, WHITE)
for (bx, by) in [(430, 210), (478, 178)]:
    arc(bx-16, by, 17, math.pi*1.15, math.pi*1.85, 6, INK)
    arc(bx+16, by, 17, math.pi*1.15, math.pi*1.85, 6, INK)

# ---------- smug storm cloud, parked ONLY over the laundry ----------
cloud = [(575, 235), (600, 150), (680, 105), (770, 92), (865, 112),
         (945, 158), (972, 228), (940, 272), (640, 278), (588, 262)]
poly([(x, y+8) for x, y in cloud], INK)
for (cx, cy, r) in [(640, 205, 72), (735, 168, 88), (840, 180, 80),
                    (920, 218, 58), (700, 238, 66), (815, 240, 64)]:
    circle(cx, cy, r, (92, 104, 138))
for (cx, cy, r) in [(720, 150, 62), (835, 162, 54), (635, 192, 46)]:
    circle(cx, cy, r, (122, 136, 168))               # top light
for (cx, cy, r) in [(700, 262, 48), (825, 264, 46), (920, 248, 36)]:
    circle(cx, cy, r, (70, 82, 116))                 # dark belly
# smug face: half-lidded eyes glancing down-left at the laundry, sly grin
for ex in (718, 828):
    ellipse(ex, 208, 34, 30, WHITE)
    circle(ex-11, 219, 13, INK)                      # pupils down-left
    circle(ex-15, 214, 4, WHITE)
    poly([(ex-36, 196), (ex+36, 196), (ex+36, 176), (ex-36, 176)], (92, 104, 138))
    line(ex-36, 197, ex+36, 197, 8, INK)             # heavy lids
arc(772, 224, 46, math.pi*0.08, math.pi*0.72, 10, INK)   # smirk
circle(818, 252, 7, INK)
arc(660, 168, 30, math.pi*1.15, math.pi*1.75, 8, INK)    # raised brow

# ---------- fence, bushes, dry ground (NO puddles anywhere) ----------
rect(0, 560, W, 700, (196, 148, 104))
for x in range(10, W, 86):
    rect(x, 548, x+62, 700, (214, 166, 116))
    poly([(x, 548), (x+31, 522), (x+62, 548)], (214, 166, 116))
    line(x+62, 548, x+62, 700, 5, (160, 116, 76))
rect(0, 596, W, 616, (176, 128, 84)); rect(0, 656, W, 676, (176, 128, 84))
for (cx, cy, r, c) in [(60, 690, 62, (62, 160, 78)), (170, 706, 52, (76, 178, 88)),
                       (905, 694, 66, (54, 142, 72)), (995, 712, 50, (66, 156, 80)),
                       (760, 712, 44, (70, 168, 84))]:
    circle(cx, cy, r, c)
for (fx, fy, c) in [(52, 668, (255, 105, 150)), (120, 700, (255, 214, 64)),
                    (205, 682, (255, 105, 150)), (880, 676, (255, 214, 64)),
                    (950, 706, (255, 130, 90)), (742, 700, (255, 105, 150))]:
    for k in range(5):
        a = k * 2*math.pi/5
        circle(fx+11*math.cos(a), fy+11*math.sin(a), 9, c)
    circle(fx, fy, 7, (255, 240, 170))
rect(0, 700, W, H, (104, 196, 92))
for y in range(700, H, 4):                            # dry grass, sun side brighter
    t = (y-700)/324
    for x in range(0, W, 16):
        f = min(1.0, max(0.0, (x-440)/260))
        c = (int((112+26*t)*(1-f) + (88+18*t)*f),
             int((204-8*t)*(1-f) + (172-4*t)*f),
             int((92-6*t)*(1-f) + (84-4*t)*f))
        rect(x, y, x+16, y+4, c)
# ground stays bone-dry grass: no stones, no puddles
# grass tufts + tiny dry flowers
for i in range(46):
    gx = (i * 173) % 1000 + 12; gy = 730 + (i * 97) % 270
    for d in (-9, 0, 9):
        line(gx, gy, gx+d, gy-24-((i*13) % 12), 5, (52, 150, 66))
for i in range(14):
    fx = (i * 241) % 980 + 20; fy = 760 + (i * 131) % 230
    circle(fx, fy, 7, (255, 214, 64) if i % 2 else (255, 130, 170))
    circle(fx, fy, 3, WHITE)

# ---------- laundry line: 7 fresh items, fully readable ----------
line(58, 330, 58, 720, 14, (120, 84, 56)); line(966, 330, 966, 720, 14, (120, 84, 56))
line(58, 330, 966, 330, 7, INK)
for x in range(58, 967, 8):                           # slight sag shadow line
    y = 330 + 10 * math.sin((x-58)/908 * math.pi)
    circle(x, y+3, 2, (120, 130, 160))

def pin(x, y, c=(255, 214, 64)):
    rect(x-7, y-22, x+7, y+16, c); line(x, y-22, x, y+16, 4, INK)

def shirt(cx, top, w, h, c, cd):
    pts = [(cx-w*0.30, top), (cx-w*0.52, top+h*0.16), (cx-w*0.38, top+h*0.34),
           (cx-w*0.30, top+h*0.28), (cx-w*0.30, top+h), (cx+w*0.30, top+h),
           (cx+w*0.30, top+h*0.28), (cx+w*0.38, top+h*0.34),
           (cx+w*0.52, top+h*0.16), (cx+w*0.30, top),
           (cx+w*0.14, top+h*0.10), (cx-w*0.14, top+h*0.10)]
    poly(pts, c); stroke(pts, 7, INK)
    poly([(cx+w*0.10, top+h*0.10), (cx+w*0.30, top+h), (cx+w*0.30, top+h*0.28),
          (cx+w*0.38, top+h*0.34), (cx+w*0.52, top+h*0.16), (cx+w*0.30, top)], cd, 0.35)
    arc(cx, top+2, w*0.15, 0, math.pi, 6, INK)
    pin(cx-w*0.26, top); pin(cx+w*0.26, top)

def dress(cx, top, w, h, c, cd):
    pts = [(cx-w*0.20, top), (cx-w*0.34, top+h*0.30), (cx-w*0.52, top+h),
           (cx+w*0.52, top+h), (cx+w*0.34, top+h*0.30), (cx+w*0.20, top),
           (cx+w*0.10, top+h*0.08), (cx-w*0.10, top+h*0.08)]
    poly(pts, c); stroke(pts, 7, INK)
    poly([(cx+w*0.05, top+h*0.08), (cx+w*0.52, top+h), (cx+w*0.30, top+h),
          (cx+w*0.12, top+h*0.30)], cd, 0.35)
    rect(cx-w*0.36, top+h*0.34, cx+w*0.36, top+h*0.42, cd)
    for dx, dy in [(-0.28, 0.62), (0.05, 0.78), (0.30, 0.58), (-0.05, 0.52)]:
        circle(cx+dx*w, top+dy*h, 9, WHITE)
    pin(cx-w*0.18, top); pin(cx+w*0.18, top)

def pants(cx, top, w, h, c, cd):
    pts = [(cx-w*0.34, top), (cx+w*0.34, top), (cx+w*0.38, top+h),
           (cx+w*0.10, top+h), (cx, top+h*0.42), (cx-w*0.10, top+h),
           (cx-w*0.38, top+h)]
    poly(pts, c); stroke(pts, 7, INK)
    rect(cx-w*0.34, top, cx+w*0.34, top+h*0.13, cd)
    line(cx, top+h*0.42, cx, top+h*0.13, 5, INK)
    pin(cx-w*0.28, top); pin(cx+w*0.28, top)

def towel(cx, top, w, h):
    rect(cx-w/2, top, cx+w/2, top+h, (32, 196, 188))
    for i, c in enumerate([(255, 255, 252), (255, 170, 60), (255, 255, 252), (240, 90, 130)]):
        rect(cx-w/2, top+h*(0.16+0.20*i), cx+w/2, top+h*(0.26+0.20*i), c)
    rect(cx+w*0.28, top, cx+w/2, top+h, (20, 150, 146))
    stroke([(cx-w/2, top), (cx+w/2, top), (cx+w/2, top+h), (cx-w/2, top+h)], 7, INK)
    pin(cx-w*0.38, top); pin(cx+w*0.38, top)

shirt(150, 336, 118, 150, (240, 72, 72), (190, 44, 52))          # 1 red tee
dress(272, 336, 116, 176, (255, 196, 40), (230, 150, 24))        # 2 yellow dress
towel(388, 336, 104, 158)                                        # 3 striped towel
# 4: the last sock pair, still being clipped by the owner (drawn later, hand on it)
shirt(600, 336, 128, 158, WHITE, (206, 220, 238))                # 5 WHITE hero shirt
dress(728, 336, 116, 176, (150, 84, 220), (112, 56, 178))        # 6 purple dress
pants(852, 336, 112, 178, (250, 128, 44), (214, 96, 28))         # 7 orange pants

# ---------- owner foreground, big betrayal face, mid-clip ----------
# leaning body (teal top, apron) bottom-left, head clear below the line
poly([(96, 1024), (116, 856), (196, 792), (330, 800), (404, 884), (420, 1024)],
     (22, 150, 160))
poly([(300, 800), (404, 884), (420, 1024), (330, 1024)], (16, 118, 130))
stroke([(96, 1024), (116, 856), (196, 792), (330, 800), (404, 884), (420, 1024)],
       8, INK, close=False)
poly([(196, 880), (330, 884), (352, 1024), (180, 1024)], (255, 240, 214))  # apron
stroke([(196, 880), (330, 884), (352, 1024), (180, 1024)], 6, INK, close=False)
rect(214, 924, 314, 1006, (255, 248, 230))            # apron pocket
stroke([(214, 924), (314, 924), (314, 1006), (214, 1006)], 5, (214, 190, 150))
for k in range(5):
    a = k * 2*math.pi/5
    circle(264+15*math.cos(a), 962+15*math.sin(a), 11, (255, 105, 150))
circle(264, 962, 9, (255, 214, 64))
# raised arm reaching up-right to clip the last sock on the line
line(356, 846, 470, 560, 52, (22, 150, 160))
line(356, 846, 470, 560, 52, (22, 150, 160))
line(430, 650, 488, 430, 40, SKIN)
line(430, 650, 488, 430, 40, SKIN)
ellipse(452, 612, 34, 30, (16, 118, 130))            # rolled sleeve cuff
# head
ellipse(248, 692, 128, 138, INK)
ellipse(248, 692, 120, 130, SKIN)
ellipse(316, 716, 52, 96, SKIN_D, 0.45)              # cheek shading
ellipse(126, 700, 20, 30, SKIN); ellipse(370, 700, 20, 30, SKIN)   # ears
# hair: bun + swept fringe
circle(150, 566, 46, INK); circle(150, 566, 40, HAIR)
for (cx, cy, r) in [(168, 584, 54), (248, 560, 62), (330, 588, 50)]:
    circle(cx, cy, r, HAIR)
poly([(132, 612), (150, 556), (350, 550), (368, 618), (316, 590),
      (248, 606), (180, 588)], HAIR)
circle(150, 566, 12, (255, 105, 150))                # hair tie
# betrayal brows: raised, inner ends up
line(162, 654, 228, 628, 14, HAIR)
line(336, 654, 270, 628, 14, HAIR)
# eyes wide, pupils rolled UP-RIGHT toward the cloud
for ex in (196, 302):
    ellipse(ex, 692, 34, 38, WHITE)
    arc(ex, 692, 34, 0, 2*math.pi, 5, INK, ry=38)
    circle(ex+13, 674, 15, INK)                      # pupil up-right
    circle(ex+18, 668, 5, WHITE)
# nose + one small drop ON the nose tip (no splash over the face)
line(252, 702, 268, 730, 7, SKIN_D)
line(268, 730, 250, 738, 7, SKIN_D)
ellipse(150, 742, 34, 20, (255, 150, 130), 0.75)
ellipse(348, 742, 34, 20, (255, 150, 130), 0.75)
# mouth: small shocked O
ellipse(250, 782, 25, 31, INK); ellipse(250, 782, 19, 25, (146, 44, 54))
ellipse(250, 796, 12, 9, (240, 110, 130))
# hand at the line, fingers pinching the clothespin + last sock pair
sock_pts = [(438, 348), (474, 348), (474, 428), (504, 456), (496, 492),
            (454, 492), (438, 462)]
poly(sock_pts, (90, 200, 120)); stroke(sock_pts, 7, INK)
rect(438, 382, 474, 400, (255, 214, 64)); rect(438, 408, 474, 424, WHITE)
sock2 = [(x+34, y+10) for x, y in sock_pts]
poly(sock2, (70, 176, 104)); stroke(sock2, 7, INK)
rect(472, 392, 508, 410, (255, 105, 150))
pin(486, 336, (240, 72, 72))
ellipse(494, 402, 30, 34, SKIN)                      # hand gripping sock top
for i, dx in enumerate((-18, -4, 10, 22)):
    line(494+dx, 376, 490+dx, 348, 13, SKIN)         # fingers up to the pin
    line(494+dx, 376, 490+dx, 348, 13, SKIN)
arc(494, 404, 30, math.pi*0.1, math.pi*0.9, 6, SKIN_D)
for dx in (-11, 3, 16):                               # finger separations
    line(494+dx, 352, 492+dx, 392, 4, SKIN_D)

# ---------- tipped overflowing laundry basket at the owner's feet ----------
poly([(392, 1024), (420, 918), (586, 884), (612, 1024)], (196, 140, 84))
for i in range(4):
    y = 918 + i*28
    line(414+i*4, y, 596-i*2, y-16, 7, (156, 104, 58))
for i in range(5):
    x = 448 + i*36
    line(x, 908, x+8, 1024, 7, (156, 104, 58))
stroke([(392, 1024), (420, 918), (586, 884), (612, 1024)], 8, INK, close=False)
ellipse(503, 900, 96, 30, (156, 104, 58))            # rim
# clothes heaped over the rim, draping down the front, one spilling out
poly([(470, 896), (486, 830), (540, 818), (566, 852), (592, 838), (596, 896)],
     (90, 160, 250))                                   # blue shirt heaped on top
stroke([(470, 896), (486, 830), (540, 818), (566, 852), (592, 838), (596, 896)],
       6, INK, close=False)
arc(528, 824, 20, 0, math.pi, 6, (60, 120, 214))       # its collar
poly([(424, 884), (492, 872), (498, 972), (470, 956), (448, 976), (432, 954)],
     (240, 90, 130))
stroke([(424, 884), (492, 872), (498, 972), (470, 956), (448, 976), (432, 954)],
       6, INK)
line(432, 920, 496, 910, 7, WHITE)                     # pink towel drape + stripe
poly([(540, 880), (606, 888), (602, 974), (576, 958), (556, 978), (544, 954)],
     (255, 214, 64))
stroke([(540, 880), (606, 888), (602, 974), (576, 958), (556, 978), (544, 954)],
       6, INK)
line(546, 922, 602, 928, 7, (240, 90, 130))            # yellow cloth drape
poly([(596, 930), (676, 962), (660, 1010), (588, 992)], (150, 84, 220))
stroke([(596, 930), (676, 962), (660, 1010), (588, 992)], 6, INK)

# ---------- startled cat fleeing toward the dry sunny side ----------
cx, cy = 742, 918
line(cx+58, cy-38, cx+104, cy-118, 17, (250, 150, 60))       # tail bolt upright
circle(cx+104, cy-122, 13, (250, 150, 60))
ellipse(cx, cy, 66, 42, (250, 150, 60))                      # body
ellipse(cx, cy, 66, 42, (250, 150, 60))
for dx in (-38, -14, 16, 40):                                # stripes
    arc(cx+dx, cy-6, 30, math.pi*1.15, math.pi*1.8, 8, (214, 104, 36))
for (lx, ly, ex_, ey) in [(-44, 30, -78, 62), (-16, 36, -30, 72),
                          (34, 34, 66, 60), (52, 24, 88, 38)]:   # legs mid-sprint
    line(cx+lx, cy+ly, cx+ex_, cy+ey, 16, (250, 150, 60))
    ellipse(cx+ex_, cy+ey, 14, 9, WHITE)
circle(cx-72, cy-34, 40, (250, 150, 60))                     # head, looking back
poly([(cx-104, cy-58), (cx-96, cy-96), (cx-72, cy-66)], (250, 150, 60))
poly([(cx-58, cy-68), (cx-34, cy-96), (cx-30, cy-56)], (250, 150, 60))
poly([(cx-97, cy-64), (cx-93, cy-86), (cx-80, cy-66)], (255, 170, 190))
poly([(cx-50, cy-70), (cx-38, cy-86), (cx-36, cy-62)], (255, 170, 190))
for ex in (cx-88, cx-56):                                    # wide shocked eyes
    ellipse(ex, cy-40, 13, 15, WHITE); circle(ex+4, cy-44, 6, INK)
ellipse(cx-72, cy-16, 10, 12, INK)                           # open yowl mouth
line(cx-108, cy-24, cx-140, cy-30, 4, INK)
line(cx-108, cy-14, cx-138, cy-8, 4, INK)
for (mx, my) in [(cx-128, cy+34), (cx-160, cy+8), (cx-118, cy+64)]:  # motion ticks
    line(mx, my, mx-34, my, 7, (52, 150, 66))

# ---------- EXACT SECOND: only 7 fat drops, all over the laundry ----------
def drop(cx, cy, r):
    # clean teardrop: pointed tip, fat round belly
    poly([(cx, cy-1.75*r), (cx-0.80*r, cy+0.30*r), (cx+0.80*r, cy+0.30*r)], DROP)
    ellipse(cx, cy+0.32*r, 0.84*r, 0.98*r, DROP)
    line(cx, cy-1.75*r, cx-0.80*r, cy+0.30*r, 5, (30, 110, 200))
    line(cx, cy-1.75*r, cx+0.80*r, cy+0.30*r, 5, (30, 110, 200))
    arc(cx, cy+0.32*r, 0.84*r, math.pi*0.02, math.pi*0.98, 5, (30, 110, 200),
        ry=0.98*r)
    ellipse(cx-r*0.32, cy+r*0.55, r*0.20, r*0.36, DROP_L)
# seven fat drops, already falling clear of the cloud, only over the laundry
for (dx, dy, dr) in [(548, 356, 15), (660, 338, 19), (724, 372, 14),
                     (798, 340, 20), (872, 366, 15), (938, 344, 17),
                     (690, 398, 12)]:
    drop(dx, dy, dr)
# HERO drop: giant, just bursting on the white shirt's chest
drop(600, 396, 25)
for k in range(9):                                            # splash crown
    a = math.pi * (0.06 + 0.11*k)
    sx, sy = 600 + 48*math.cos(a), 450 - 34*math.sin(a)
    line(600 + 22*math.cos(a), 446 - 10*math.sin(a), sx, sy, 8, DROP)
    circle(sx, sy, 8, DROP)
ellipse(600, 454, 36, 13, DROP)                               # wet blotch spreading
ellipse(600, 454, 22, 8, DROP_L)
ellipse(600, 480, 20, 8, DROP, 0.55)                          # first soak drip
# the single small drop landing on the owner's nose tip
drop(272, 748, 9)

# ---------- downsample + write PNG ----------
out = bytearray(W*H*3)
for y in range(H):
    for x in range(W):
        acc = [0, 0, 0]
        for dy in range(S):
            base = ((y*S+dy)*W*S + x*S) * 3
            for dx in range(S):
                i = base + dx*3
                acc[0] += buf[i]; acc[1] += buf[i+1]; acc[2] += buf[i+2]
        o = (y*W + x) * 3
        out[o:o+3] = bytes(v // (S*S) for v in acc)

raw = b"".join(b"\x00" + bytes(out[y*W*3:(y+1)*W*3]) for y in range(H))
def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))
os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
print("wrote /output/entry.png", len(png), "bytes")
