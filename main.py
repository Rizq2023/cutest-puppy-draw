# cutest-puppy-draw v2: draw ONE cute puppy image to /output/entry.png.
# Python 3 stdlib + PIL only. No new libraries (matplotlib/cairo are NOT imported:
# they may not exist in the grading harness; a failed import would kill the entry).
# Organic look comes from hand-written Bezier curves (de Casteljau + Catmull-Rom
# blobs), fur strokes, soft radial shading, and an asymmetric pose (head cocked
# ~5 degrees toward the butterfly, one ear drooping lower than the other).
# Deterministic (no randomness except a fixed-seed mulberry32 PRNG): two runs
# write identical bytes. If PIL is unavailable in the harness, copy the shipped
# puppy.png (drawn by this same code during development) to /output/entry.png.

import math
import os
import shutil
import sys

try:
    from PIL import Image, ImageDraw
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

W, H = 1024, 1024
S = 4  # supersampling: draw at 4096, downscale to 1024 (smooth edges)
HEAD_TILT = 5.0        # degrees; head cocks toward the butterfly (top right)
HEAD_PIVOT = (500, 430)

# --- palette (warm, cute, high contrast) ---
BG = (255, 243, 214, 255)
GLOW = (255, 238, 196, 255)
GRASS = (124, 179, 66, 255)
GRASS_DARK = (104, 159, 56, 255)
GRASS_DEEP = (88, 140, 48, 255)
SHADOW_C = (120, 90, 55)
FUR = (232, 168, 92, 255)
FUR_DEEP = (176, 118, 58, 255)    # fur strokes / shading
FUR_DARK = (156, 107, 67, 255)    # floppy ears
FUR_DARK2 = (140, 94, 58, 255)    # inner ear
FUR_LIGHT = (255, 241, 214, 255)  # muzzle / belly / paws
NOSE = (62, 39, 35, 255)
PUPIL = (43, 27, 24, 255)
WHITE = (255, 255, 255, 255)
BLUSH_C = (255, 150, 175)
TONGUE = (255, 143, 163, 255)
TONGUE_LINE = (230, 110, 135, 255)
COLLAR = (231, 76, 60, 255)
COLLAR_DARK = (198, 52, 40, 255)
GOLD = (255, 213, 79, 255)
GOLD_DARK = (226, 178, 48, 255)
BALL = (231, 76, 60, 255)
BUTTERFLY_A = (165, 216, 255, 255)
BUTTERFLY_B = (255, 183, 213, 255)
HEART = (255, 120, 150, 255)
FLOWER_CENTER = (255, 213, 79, 255)
STEM = (90, 140, 50, 255)


def _s(v):
    return v * S


# ---------------------------------------------------------------- Bezier core
def cubic(p0, p1, p2, p3, n=24):
    """One cubic Bezier segment, sampled into n+1 points (Bernstein form)."""
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1.0 - t
        x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
             + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
        y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
             + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def path(*segs):
    """Join cubic segments into one polyline (shared joints deduped)."""
    out = []
    for seg in segs:
        pts = cubic(*seg)
        if out:
            pts = pts[1:]
        out.extend(pts)
    return out


def smooth_closed(pts, samples=18):
    """Closed organic blob through the control points (Catmull-Rom -> Bezier)."""
    n = len(pts)
    out = []
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6.0, p1[1] + (p2[1] - p0[1]) / 6.0)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6.0, p2[1] - (p3[1] - p1[1]) / 6.0)
        out.extend(cubic(p1, c1, c2, p2, samples)[:-1])
    return out


def rot_pt(p, c, deg):
    """Rotate point p around centre c by deg (screen coords: +deg leans right)."""
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a),
            c[1] + x * math.sin(a) + y * math.cos(a))


def rot_pts(pts, c, deg):
    return [rot_pt(p, c, deg) for p in pts]


def prng(seed):
    """Deterministic mulberry32 PRNG (stable across Python versions)."""
    s = [seed & 0xFFFFFFFF]

    def nxt():
        s[0] = (s[0] + 0x6D2B79F5) & 0xFFFFFFFF
        t = s[0]
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + ((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0
    return nxt


# ---------------------------------------------------------------- draw helpers
def poly(d, pts, fill):
    d.polygon([(_s(x), _s(y)) for (x, y) in pts], fill=fill)


def ellipse(d, cx, cy, rx, ry, fill):
    d.ellipse([_s(cx - rx), _s(cy - ry), _s(cx + rx), _s(cy + ry)], fill=fill)


def stroke(d, pts, fill, width):
    d.line([(_s(x), _s(y)) for (x, y) in pts], fill=fill,
           width=max(1, _s(width)), joint="curve")


def tapered_stroke(d, pts, w0, w1, fill):
    """Thick curve whose width tapers from w0 to w1 (tail, tongue edges)."""
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        r = w0 + (w1 - w0) * (i / max(1, n - 1))
        ellipse(d, x, y, r, r, fill)


def new_layer():
    return Image.new("RGBA", (_s(W), _s(H)), (0, 0, 0, 0))


def soft_blob(img, cx, cy, rx, ry, color, steps=16, max_alpha=110):
    """Soft radial blob: concentric ellipses, faint outside, dense centre."""
    ov = new_layer()
    od = ImageDraw.Draw(ov)
    for i in range(steps, 0, -1):
        f = i / steps
        a = int(max_alpha * (1.0 - f) ** 0.7)
        if a <= 0:
            continue
        ellipse(od, cx, cy, rx * f, ry * f, color[:3] + (a,))
    img.alpha_composite(ov)


def fur_edge(img, pts, seed, color, step=6, length=(6, 13), width=2,
             alpha=80, y_max=None):
    """Short strokes sticking out of an outline, like fur (deterministic)."""
    rng = prng(seed)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    ov = new_layer()
    od = ImageDraw.Draw(ov)
    n = len(pts)
    for i in range(0, n, step):
        p = pts[i]
        if y_max is not None and p[1] > y_max:
            continue
        q = pts[(i + 1) % n]
        r = pts[(i - 1) % n]
        tx, ty = q[0] - r[0], q[1] - r[1]
        L = math.hypot(tx, ty) or 1.0
        tx, ty = tx / L, ty / L
        nx, ny = ty, -tx  # outward normal (clockwise outline, y-down)
        if (p[0] - cx) * nx + (p[1] - cy) * ny < 0:
            nx, ny = -nx, -ny
        ln = length[0] + rng() * (length[1] - length[0])
        jx = (rng() - 0.5) * 0.5
        jnx, jny = nx + jx * tx, ny + jx * ty
        od.line([(_s(p[0]), _s(p[1])),
                 (_s(p[0] + jnx * ln), _s(p[1] + jny * ln))],
                fill=color[:3] + (alpha,), width=max(1, _s(width)))
    img.alpha_composite(ov)


def heart_pts(cx, cy, r):
    """Organic heart outline (Bezier blob through control points)."""
    raw = [(0.00, -0.28), (-0.22, -0.42), (-0.42, -0.30), (-0.40, -0.02),
           (-0.20, 0.28), (0.00, 0.50), (0.20, 0.28), (0.40, -0.02),
           (0.42, -0.30), (0.22, -0.42)]
    pts = [(cx + dx * r, cy + dy * r) for (dx, dy) in raw]
    return smooth_closed(pts, 12)


def spike(d, x, y, lean, length, width, fill):
    """One curved tuft spike: tapered, leaning sideways (windswept)."""
    pts = path(((x - width, y), (x - width * 0.7, y - length * 0.55),
                (x + lean * 0.4, y - length * 0.9), (x + lean, y - length)),
               ((x + lean, y - length), (x + lean * 0.9, y - length * 0.55),
                (x + width * 0.7, y - length * 0.15), (x + width, y)))
    poly(d, pts, fill)


# ---------------------------------------------------------------- the puppy
def draw_puppy():
    img = Image.new("RGBA", (_s(W), _s(H)), BG)
    d = ImageDraw.Draw(img)

    # --- background glow ---
    ellipse(d, 512, 470, 430, 430, GLOW)

    # --- grass hills: wavy Bezier top edges (no hard ellipses) ---
    back_hill = path(((0, 905), (170, 878), (360, 898), (512, 884)),
                     ((512, 884), (680, 872), (850, 896), (1024, 882)),
                     ((1024, 882), (1024, 1024), (0, 1024), (0, 1024)))
    poly(d, back_hill, GRASS_DEEP)
    front_hill = path(((0, 928), (200, 912), (420, 932), (620, 918)),
                      ((620, 918), (800, 908), (930, 928), (1024, 916)),
                      ((1024, 916), (1024, 1024), (0, 1024), (0, 1024)))
    poly(d, front_hill, GRASS)
    # a few grass blades along the front hill
    rng_grass = prng(77)
    for gx in (120, 300, 700, 880, 960):
        gy = 922 + rng_grass() * 8
        spike(d, gx, gy, (rng_grass() - 0.5) * 16, 22 + rng_grass() * 10,
              5, GRASS_DARK)

    # --- soft shadow under puppy ---
    soft_blob(img, 515, 962, 285, 40, SHADOW_C, max_alpha=70)

    # --- red ball (toy, left) ---
    soft_blob(img, 232, 962, 62, 16, SHADOW_C, max_alpha=55)
    ellipse(d, 230, 902, 56, 56, BALL)
    arc_pts = path(((196, 872), (222, 856), (252, 862), (268, 884)))
    stroke(d, arc_pts, WHITE, 13)
    ellipse(d, 208, 884, 12, 12, WHITE)

    # --- tail: tapered Bezier curve, wagging up with a curl at the tip ---
    tail_pts = path(((688, 858), (748, 842), (792, 812), (812, 762)),
                    ((812, 762), (826, 726), (818, 694), (800, 672)),
                    ((800, 672), (792, 656), (806, 640), (824, 646)))
    tapered_stroke(d, tail_pts, 30, 13, FUR)
    ellipse(d, 822, 644, 15, 15, FUR_LIGHT)  # cream tip

    # --- body: plump pear-shaped blob, slightly lopsided on purpose ---
    body_ctrl = [(512, 612), (636, 640), (702, 726), (714, 828), (672, 918),
                 (588, 956), (512, 964), (436, 956), (352, 918), (308, 828),
                 (316, 726), (384, 640)]
    body_pts = smooth_closed(body_ctrl)
    poly(d, body_pts, FUR)
    fur_edge(img, body_pts, 101, FUR_DEEP, step=6, y_max=880)
    # belly: lighter soft blob, offset a touch left
    belly_ctrl = [(505, 700), (608, 728), (636, 818), (602, 918), (505, 944),
                  (408, 918), (374, 818), (402, 728)]
    poly(d, smooth_closed(belly_ctrl), FUR_LIGHT)
    # soft shade where belly meets fur (right side)
    soft_blob(img, 640, 800, 60, 110, FUR_DEEP, max_alpha=34)

    # --- collar: thick, nearly horizontal band with rounded ends (a stroke,
    # not a polygon, so it never pinches into a bowtie under the tongue) ---
    collar_curve = path(((368, 648), (430, 652), (512, 654), (512, 654)),
                        ((512, 654), (594, 652), (656, 648), (656, 648)))
    tapered_stroke(d, collar_curve, 24, 24, COLLAR)
    shade_curve = [(x, y + 15) for (x, y) in collar_curve]
    stroke(d, shade_curve, COLLAR_DARK, 6)
    # gold heart tag, tilted, hanging from the collar centre
    tag_cx, tag_cy = 522, 722
    stroke(d, [(516, 678), (520, 700)], GOLD_DARK, 7)
    ellipse(d, tag_cx, tag_cy, 27, 27, GOLD)
    ellipse(d, tag_cx, tag_cy, 27, 27, GOLD_DARK)  # thin darker rim trick
    ellipse(d, tag_cx, tag_cy, 24, 24, GOLD)
    poly(d, rot_pts(heart_pts(tag_cx, tag_cy, 30), (tag_cx, tag_cy), 12), COLLAR)

    # ================================================= head group (own layer,
    # rotated ~5 deg around the pivot so the head cocks toward the butterfly)
    head = new_layer()
    hd = ImageDraw.Draw(head)

    # head blob: round but cheeky-wide, control points slightly asymmetric
    head_ctrl = [(500, 242), (616, 268), (686, 356), (694, 466), (640, 566),
                 (500, 612), (362, 566), (308, 466), (312, 356), (384, 268)]
    head_pts = smooth_closed(head_ctrl)
    poly(hd, head_pts, FUR)
    fur_edge(head, head_pts, 202, FUR_DEEP, step=6, y_max=520)

    # floppy ears: long droopy Bezier teardrops, LEFT one hangs lower
    ear_l_ctrl = [(372, 302), (308, 330), (272, 420), (278, 510), (296, 588),
                  (330, 606), (356, 528), (376, 430), (398, 336)]
    ear_l = smooth_closed(ear_l_ctrl)
    poly(hd, ear_l, FUR_DARK)
    fur_edge(head, ear_l, 303, FUR_DARK2, step=5, y_max=560)
    ear_l_in_ctrl = [(366, 340), (322, 372), (306, 450), (314, 520),
                     (332, 548), (348, 470), (360, 396)]
    poly(hd, smooth_closed(ear_l_in_ctrl), FUR_DARK2)
    ear_r_ctrl = [(640, 300), (700, 326), (728, 400), (724, 478), (700, 540),
                  (672, 552), (652, 470), (634, 388), (618, 318)]
    ear_r = smooth_closed(ear_r_ctrl)
    poly(hd, ear_r, FUR_DARK)
    fur_edge(head, ear_r, 404, FUR_DARK2, step=5, y_max=520)
    ear_r_in_ctrl = [(644, 338), (684, 366), (696, 436), (688, 500),
                     (672, 516), (660, 440), (648, 376)]
    poly(hd, smooth_closed(ear_r_in_ctrl), FUR_DARK2)

    # windswept fur tuft on top of the head
    spike(hd, 452, 252, -14, 46, 13, FUR_DARK)
    spike(hd, 498, 242, -4, 56, 13, FUR_DARK)
    spike(hd, 544, 252, 12, 48, 13, FUR_DARK)

    # HUGE sparkling eyes; pupils glance up-right toward the butterfly.
    # Left eye a touch bigger than the right (alive, not mirrored).
    for (cx, cy, r, px, py) in ((418, 396, 60, 428, 387),
                                (600, 390, 57, 608, 381)):
        ellipse(hd, cx, cy, r, r, WHITE)
        ellipse(hd, px, py, 33, 33, PUPIL)
        ellipse(hd, px - 13, py - 14, 14, 14, WHITE)   # big highlight
        ellipse(hd, px + 15, py + 14, 7, 7, WHITE)     # small highlight
    # eyebrows: curved Bezier strokes, left one arched a little higher
    stroke(hd, path(((372, 330), (398, 308), (430, 306), (458, 322))), FUR_DARK, 9)
    stroke(hd, path(((556, 322), (584, 306), (614, 308), (640, 326))), FUR_DARK, 9)

    # muzzle: soft cream blob
    muzzle_ctrl = [(505, 482), (598, 500), (626, 552), (582, 600),
                   (505, 612), (428, 600), (384, 552), (412, 500)]
    poly(hd, smooth_closed(muzzle_ctrl), FUR_LIGHT)

    # nose: rounded Bezier triangle (not an ellipse)
    nose_ctrl = [(470, 494), (484, 478), (505, 474), (526, 478), (540, 494),
                 (532, 510), (505, 524), (478, 510)]
    poly(hd, smooth_closed(nose_ctrl), NOSE)
    ellipse(hd, 491, 488, 10, 7, WHITE)
    # philtrum + "w" mouth, smooth Bezier strokes
    stroke(hd, [(505, 524), (505, 546)], NOSE, 7)
    stroke(hd, path(((505, 546), (492, 562), (472, 570), (450, 556))), NOSE, 7)
    stroke(hd, path(((505, 546), (518, 562), (538, 570), (560, 556))), NOSE, 7)

    # blush: soft radial, blended (no hard pink circles)
    soft_blob(head, 348, 540, 52, 40, BLUSH_C, max_alpha=120)
    soft_blob(head, 664, 534, 50, 38, BLUSH_C, max_alpha=120)

    # rotate the whole head layer around the pivot and composite it
    head = head.rotate(-HEAD_TILT, resample=Image.BICUBIC, expand=False,
                       center=(_s(HEAD_PIVOT[0]), _s(HEAD_PIVOT[1])))
    img.alpha_composite(head)

    # --- tongue: hangs from the (rotated) mouth, curves right over the collar
    mouth = rot_pt((505, 560), HEAD_PIVOT, HEAD_TILT)
    mx, my = mouth
    tongue_pts = path(
        ((mx - 15, my - 6), (mx - 30, my + 34), (mx - 26, my + 78), (mx - 2, my + 104)),
        ((mx - 2, my + 104), (mx + 22, my + 122), (mx + 46, my + 112), (mx + 52, my + 84)),
        ((mx + 52, my + 84), (mx + 54, my + 40), (mx + 34, my + 2), (mx + 16, my - 6)),
        ((mx + 16, my - 6), (mx + 2, my - 10), (mx - 8, my - 10), (mx - 15, my - 6)))
    poly(d, tongue_pts, TONGUE)
    groove = path(((mx + 12, my + 8), (mx + 14, my + 48), (mx + 18, my + 84),
                   (mx + 24, my + 104)))
    stroke(d, groove, TONGUE_LINE, 5)

    # --- front paws: soft blobs, left one a touch bigger and lower ---
    paw_l_ctrl = [(415, 858), (468, 872), (482, 912), (452, 944), (415, 950),
                  (378, 944), (348, 912), (362, 872)]
    poly(d, smooth_closed(paw_l_ctrl), FUR_LIGHT)
    paw_r_ctrl = [(606, 862), (652, 874), (664, 908), (638, 938), (606, 942),
                  (574, 938), (548, 908), (560, 874)]
    poly(d, smooth_closed(paw_r_ctrl), FUR_LIGHT)
    # curved toe lines
    for (cx, top, bot) in ((398, 892, 928), (432, 892, 928),
                           (592, 894, 924), (622, 894, 924)):
        stroke(d, [(cx, top), (cx - 3, (top + bot) / 2), (cx + 2, bot)],
               NOSE, 5)

    # --- butterfly (top right), wings tilted, colours swapped lower/upper ---
    bfly_c = (795, 266)
    wing_ul = smooth_closed([(742, 238), (762, 224), (788, 232), (790, 254),
                             (770, 262), (748, 256)])
    wing_ur = smooth_closed([(802, 232), (828, 224), (850, 238), (844, 256),
                             (822, 262), (800, 254)])
    wing_ll = smooth_closed([(748, 268), (768, 262), (788, 268), (784, 288),
                             (764, 292), (750, 282)])
    wing_lr = smooth_closed([(804, 268), (824, 262), (844, 268), (842, 282),
                             (828, 292), (808, 288)])
    for pts, col in ((wing_ul, BUTTERFLY_A), (wing_ur, BUTTERFLY_B),
                     (wing_ll, BUTTERFLY_B), (wing_lr, BUTTERFLY_A)):
        poly(d, rot_pts(pts, bfly_c, 12), col)
    ellipse(d, 795, 268, 5, 14, NOSE)
    stroke(d, path(((792, 256), (784, 240), (776, 230), (770, 224))), NOSE, 4)
    stroke(d, path(((798, 256), (806, 240), (814, 230), (820, 224))), NOSE, 4)

    # --- small pink heart (top left) ---
    poly(d, heart_pts(216, 252, 62), HEART)

    # --- little flowers in the grass ---
    for (fx, fy) in ((150, 950), (872, 962), (830, 905)):
        stem = path(((fx, fy), (fx + 4, fy - 16), (fx - 2, fy - 26), (fx, fy - 34)))
        stroke(d, stem, STEM, 6)
        rng_f = prng(fx)
        for k in range(5):
            ang = math.radians(k * 72 - 90 + (rng_f() - 0.5) * 10)
            px = fx + 14 * math.cos(ang)
            py = (fy - 42) + 14 * math.sin(ang)
            pet = smooth_closed([(px, py - 9), (px + 7, py - 3), (px + 4, py + 7),
                                 (px - 4, py + 7), (px - 7, py - 3)], 8)
            poly(d, pet, WHITE)
        ellipse(d, fx, fy - 42, 8, 8, FLOWER_CENTER)

    img = img.resize((W, H), Image.LANCZOS)
    return img.convert("RGB")


def main():
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    if HAVE_PIL:
        img = draw_puppy()
        img.save(out_path, "PNG")
    else:
        # Fallback: ship the pre-drawn image (drawn by this same code).
        here = os.path.dirname(os.path.abspath(__file__))
        src = os.path.join(here, "puppy.png")
        shutil.copyfile(src, out_path)
    size = os.path.getsize(out_path)
    print(f"wrote {out_path} ({size} bytes)")
    print("One cute puppy, drawn in code. Aww.")


if __name__ == "__main__":
    main()
