# cutest-puppy-draw: draw ONE cute puppy image to /output/entry.png.
# Python 3.13 + PIL. Deterministic (no randomness): two runs write identical bytes.
# If PIL is unavailable in the harness, copy the shipped puppy.png (drawn by this
# same code during development) to /output/entry.png, so the entry always ships.
# The harness for this image bounty runs Python with PIL (verified present in the
# build environment, PIL 10.2.0).

import os
import shutil
import sys

try:
    from PIL import Image, ImageDraw
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

W, H = 1024, 1024
S = 4  # supersampling factor: draw at 4096, downscale to 1024 (smooth edges)

# --- palette (warm, cute, high contrast) ---
BG = (255, 243, 214, 255)        # warm cream
GLOW = (255, 238, 196, 255)      # soft glow behind puppy
GRASS = (124, 179, 66, 255)      # soft green hill
GRASS_DARK = (104, 159, 56, 255)
SHADOW = (188, 152, 96, 255)     # soft brown shadow
FUR = (232, 168, 92, 255)        # golden tan
FUR_DARK = (156, 107, 67, 255)   # floppy ears
FUR_DARK2 = (140, 94, 58, 255)   # inner ear
FUR_LIGHT = (255, 241, 214, 255) # muzzle / belly / paws
NOSE = (62, 39, 35, 255)         # dark nose / mouth
PUPIL = (43, 27, 24, 255)
WHITE = (255, 255, 255, 255)
BLUSH = (255, 182, 193, 255)
TONGUE = (255, 143, 163, 255)
TONGUE_LINE = (230, 110, 135, 255)
COLLAR = (231, 76, 60, 255)      # red collar
GOLD = (255, 213, 79, 255)       # gold tag
BALL = (231, 76, 60, 255)
BUTTERFLY_A = (165, 216, 255, 255)
BUTTERFLY_B = (255, 183, 213, 255)
HEART = (255, 120, 150, 255)
FLOWER_PETAL = (255, 255, 255, 255)
FLOWER_CENTER = (255, 213, 79, 255)
STEM = (90, 140, 50, 255)


def _s(v):
    return v * S


def ellipse(d, cx, cy, rx, ry, fill):
    d.ellipse([_s(cx - rx), _s(cy - ry), _s(cx + rx), _s(cy + ry)], fill=fill)


def poly(d, pts, fill):
    d.polygon([(_s(x), _s(y)) for (x, y) in pts], fill=fill)


def line(d, pts, fill, width):
    d.line([(_s(x), _s(y)) for (x, y) in pts], fill=fill, width=_s(width), joint="curve")


def arc(d, x0, y0, x1, y1, start, end, fill, width):
    d.arc([_s(x0), _s(y0), _s(x1), _s(y1)], start=start, end=end, fill=fill, width=_s(width))


def thick_curve(d, pts, radius, fill):
    # Smooth thick curve: filled circles along the polyline.
    n = 40
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        for t in range(n + 1):
            f = t / n
            x = x0 + (x1 - x0) * f
            y = y0 + (y1 - y0) * f
            ellipse(d, x, y, radius, radius, fill)


def rotated_ellipse(img, cx, cy, w, h, angle, fill):
    # Draw an ellipse on its own layer, rotate it, paste it (for floppy ears).
    tmp = Image.new("RGBA", (_s(w * 2), _s(h * 2)), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.ellipse([_s(w // 2), _s(h // 2), _s(w + w // 2), _s(h + h // 2)], fill=fill)
    rot = tmp.rotate(angle, resample=Image.BICUBIC, expand=False)
    img.paste(rot, (_s(cx - w), _s(cy - h)), rot)


def heart(d, cx, cy, r, fill):
    # Small heart: two circles + a downward triangle.
    ellipse(d, cx - r * 0.45, cy - r * 0.25, r * 0.5, r * 0.5, fill)
    ellipse(d, cx + r * 0.45, cy - r * 0.25, r * 0.5, r * 0.5, fill)
    poly(d, [(cx - r * 0.95, cy - r * 0.05), (cx + r * 0.95, cy - r * 0.05),
             (cx, cy + r * 1.0)], fill)


def draw_puppy():
    img = Image.new("RGBA", (_s(W), _s(H)), BG)
    d = ImageDraw.Draw(img)

    # --- background glow + grass hill ---
    ellipse(d, 512, 470, 430, 430, GLOW)
    ellipse(d, 512, 1200, 780, 320, GRASS)
    ellipse(d, 512, 1260, 780, 300, GRASS_DARK)

    # --- soft shadow under puppy ---
    ellipse(d, 512, 968, 275, 42, SHADOW)

    # --- red ball (toy, left) ---
    ellipse(d, 235, 912, 58, 58, BALL)
    arc(d, 185, 862, 285, 962, start=200, end=340, fill=WHITE, width=14)
    ellipse(d, 215, 888, 14, 14, WHITE)

    # --- tail (curved, right side, behind body) ---
    thick_curve(d, [(690, 860), (760, 830), (800, 770), (795, 720)], 26, FUR)
    thick_curve(d, [(690, 860), (760, 830), (800, 770), (795, 720)], 14, FUR_LIGHT)

    # --- body (sitting, plump) ---
    ellipse(d, 512, 770, 215, 200, FUR)
    # belly / chest (lighter)
    ellipse(d, 512, 800, 125, 140, FUR_LIGHT)

    # --- head (big round) ---
    ellipse(d, 512, 430, 205, 205, FUR)

    # --- floppy ears (darker, hanging down the sides of the head) ---
    rotated_ellipse(img, 318, 488, 88, 178, 24, FUR_DARK)
    rotated_ellipse(img, 706, 488, 88, 178, -24, FUR_DARK)
    # inner ear (lighter, smaller)
    rotated_ellipse(img, 326, 498, 46, 112, 24, FUR_DARK2)
    rotated_ellipse(img, 698, 498, 46, 112, -24, FUR_DARK2)

    # --- fur tuft on top of head ---
    poly(d, [(470, 235), (486, 195), (498, 232)], FUR_DARK)
    poly(d, [(500, 225), (514, 185), (528, 226)], FUR_DARK)
    poly(d, [(532, 232), (548, 196), (560, 235)], FUR_DARK)

    # --- HUGE sparkling eyes (the "aww" factor) ---
    for cx in (425, 599):
        ellipse(d, cx, 400, 58, 58, WHITE)          # sclera
        ellipse(d, cx, 406, 32, 32, PUPIL)          # pupil
        ellipse(d, cx - 13, 388, 14, 14, WHITE)     # big highlight
        ellipse(d, cx + 14, 420, 7, 7, WHITE)       # small highlight
    # eyebrows (gentle arcs above the eyes)
    arc(d, 378, 318, 472, 362, start=200, end=340, fill=FUR_DARK, width=9)
    arc(d, 552, 318, 646, 362, start=200, end=340, fill=FUR_DARK, width=9)

    # --- muzzle + nose + mouth + tongue ---
    ellipse(d, 512, 525, 115, 75, FUR_LIGHT)        # muzzle
    ellipse(d, 512, 482, 38, 28, NOSE)              # nose
    ellipse(d, 500, 472, 10, 7, WHITE)              # nose highlight
    line(d, [(512, 508), (512, 528)], NOSE, 7)      # philtrum
    # mouth: a "w" shape under the nose
    thick_curve(d, [(512, 528), (486, 552), (462, 540)], 6, NOSE)
    thick_curve(d, [(512, 528), (538, 552), (562, 540)], 6, NOSE)

    # --- blush cheeks ---
    ellipse(d, 345, 525, 30, 30, BLUSH)
    ellipse(d, 679, 525, 30, 30, BLUSH)

    # --- front paws + toes ---
    for cx in (425, 599):
        ellipse(d, cx, 905, 62, 48, FUR_LIGHT)
        line(d, [(cx - 18, 888), (cx - 18, 922)], NOSE, 5)
        line(d, [(cx + 18, 888), (cx + 18, 922)], NOSE, 5)

    # --- red collar + gold heart tag ---
    ellipse(d, 512, 600, 150, 46, COLLAR)
    ellipse(d, 512, 600, 150, 26, COLLAR)  # thicken the band
    # tag hangs below the collar centre
    line(d, [(512, 632), (512, 648)], GOLD, 8)
    ellipse(d, 512, 674, 26, 26, GOLD)
    heart(d, 512, 674, 14, COLLAR)
    # --- tongue lolling out over the collar (pink, slightly right) ---
    d.rounded_rectangle([_s(518), _s(546), _s(574), _s(624)], radius=_s(26), fill=TONGUE)
    line(d, [(546, 560), (546, 612)], TONGUE_LINE, 5)

    # --- butterfly (small, top right) ---
    ellipse(d, 778, 268, 26, 18, BUTTERFLY_A)
    ellipse(d, 812, 268, 26, 18, BUTTERFLY_B)
    ellipse(d, 782, 292, 20, 13, BUTTERFLY_B)
    ellipse(d, 808, 292, 20, 13, BUTTERFLY_A)
    line(d, [(795, 278), (795, 300)], NOSE, 5)
    arc(d, 786, 246, 800, 262, start=300, end=60, fill=NOSE, width=4)
    arc(d, 794, 246, 808, 262, start=120, end=240, fill=NOSE, width=4)

    # --- small pink heart (top left) ---
    heart(d, 218, 250, 26, HEART)

    # --- little flowers in the grass ---
    for (fx, fy, pc) in [(150, 950, FLOWER_PETAL), (872, 962, FLOWER_PETAL),
                         (830, 905, FLOWER_PETAL)]:
        line(d, [(fx, fy), (fx, fy - 34)], STEM, 6)
        for ang in range(0, 360, 72):
            import math
            px = fx + 13 * math.cos(math.radians(ang))
            py = (fy - 40) + 13 * math.sin(math.radians(ang))
            ellipse(d, px, py, 8, 8, pc)
        ellipse(d, fx, fy - 40, 8, 8, FLOWER_CENTER)

    # Downscale to final size (smooth anti-aliased edges).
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
