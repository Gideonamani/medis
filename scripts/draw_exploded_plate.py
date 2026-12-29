#!/usr/bin/env python3
"""Draw an Explore accessory's exploded view as a numbered line plate with a key, like a parts figure.

    python scripts/draw_exploded_plate.py <model-id> <out.png>

The parts are posed at the end of the accessory's own explode moves and drawn by OpenCASCADE hidden-line removal.
Numbers are this drawing's own item numbers, not manufacturer figure or part numbers.
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from bake_accessory import ACCESSORIES, _first, build_parts, explode_offset  # noqa: E402

# model id -> (direction from the model to the eye, screen-up direction). A model without an entry gets DEFAULT_VIEW;
# add one when another angle keeps the explode chains apart on the sheet.
DEFAULT_VIEW = ((0.6, 0.6, 0.45), (0.0, 0.0, 1.0))
VIEWS = {"bendix-psh5bd-carburetor": ((-0.5, 0.82, -0.24), (-1.0, 0.0, 0.0)), "marvel-schebler-ma45-carburetor": ((-0.55, -0.8, 0.25), (0.0, 0.0, 1.0))}
NOTE = "Reconstructed teaching geometry. Not a manufacturer drawing and not for maintenance."
WIDTH = 4200
INK, SOFT, PAPER = (20, 20, 20), (120, 120, 120), (255, 255, 255)


def item_key(name: str) -> str:
    """Identical parts share one item: the instance number is dropped."""
    return re.sub(r"_\d+$", "", name)


def label(key: str) -> str:
    words = key.replace("_quarter_npt", " (1/4 NPT)").replace("_eighth_npt", " (1/8 NPT)").replace("_66224", " 66224")
    words = words.replace("amc_", "altitude_unit_").replace("ico_", "cut-off_").replace("_e_cover", "_cover")
    words = words.replace("regulator_a_", "regulator_inner_").replace("regulator_b_", "regulator_centre_")
    words = words.replace("regulator_d_", "regulator_fuel_")
    return words.replace("_", " ").capitalize().replace("npt", "NPT").replace("cutoff", "cut-off")


def main() -> int:
    import build123d as bd
    from PIL import Image, ImageDraw, ImageFont

    if len(sys.argv) != 3 or sys.argv[1] not in ACCESSORIES:
        sys.exit(f"usage: draw_exploded_plate.py <model-id> <out.png>; models: {', '.join(sorted(ACCESSORIES))}")
    accessory = ACCESSORIES[sys.argv[1]]
    eye, up = VIEWS.get(sys.argv[1], DEFAULT_VIEW)
    title = f"Exploded view: {accessory.title}"
    eye = bd.Vector(*eye).normalized()
    up_v = bd.Vector(*up)
    up_v = (up_v - eye * up_v.dot(eye)).normalized()
    right = up_v.cross(eye).normalized()

    def project(point) -> tuple[float, float]:
        p = bd.Vector(*point)
        return p.dot(right), p.dot(up_v)

    placed, boxes, names = [], [], []
    for name, shape, _ in build_parts(accessory):
        moved = shape.moved(bd.Location(explode_offset(_first(accessory.explode, name), 1.0)))
        corners = [project(tuple(v)) for v in moved.vertices()] or [project(tuple(moved.center()))]
        bb = moved.bounding_box()
        corners += [project((x, y, z)) for x in (bb.min.X, bb.max.X) for y in (bb.min.Y, bb.max.Y)
                    for z in (bb.min.Z, bb.max.Z)] if len(corners) < 3 else []
        xs, ys = [c[0] for c in corners], [c[1] for c in corners]
        placed.append(moved)
        names.append(name)
        boxes.append((min(xs) - 1.5, min(ys) - 1.5, max(xs) + 1.5, max(ys) + 1.5))

    visible, _ = bd.Compound(children=placed).project_to_viewport(
        viewport_origin=tuple(eye * 5000), viewport_up=tuple(up_v), look_at=(0, 0, 0))
    lines = []
    for edge in visible:
        steps = 1 if edge.geom_type == bd.GeomType.LINE else max(8, min(60, int(edge.length)))
        lines.append([((edge @ (i / steps)).X, (edge @ (i / steps)).Y) for i in range(steps + 1)])

    # Layout: the key on the left, the drawing on the right.
    xmin = min(x for line in lines for x, _ in line) - 30
    xmax = max(x for line in lines for x, _ in line) + 30
    ymin = min(y for line in lines for _, y in line) - 30
    ymax = max(y for line in lines for _, y in line) + 30
    keys = list(dict.fromkeys(item_key(n) for n in names))
    key_w = 1000
    scale = (WIDTH - key_w - 80) / (xmax - xmin)
    rows = (len(keys) + 1) // 2
    height = int(max((ymax - ymin) * scale + 260, rows * 34 + 220))

    def screen(x: float, y: float) -> tuple[float, float]:
        return key_w + 40 + (x - xmin) * scale, 130 + (ymax - y) * scale

    image = Image.new("RGB", (WIDTH, height), PAPER)
    draw = ImageDraw.Draw(image)
    fonts = Path("/usr/share/fonts/truetype/dejavu")

    def font(size: int, bold: bool = False):
        face = fonts / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
        return ImageFont.truetype(str(face), size) if face.exists() else ImageFont.load_default(size)

    part_rects = []
    for box in boxes:
        (ax, ay), (bx, by) = screen(box[0], box[3]), screen(box[2], box[1])
        part_rects.append((ax, ay, bx, by))

    def inside(px: float, py: float, rect) -> bool:
        return rect[0] <= px <= rect[2] and rect[1] <= py <= rect[3]

    # Assembly lines: dashed, from where a part sits to where it is drawn, only in the clear space between parts.
    for index, name in enumerate(names):
        move = _first(accessory.explode, name)
        if move is None:
            continue
        end = placed[index].center()
        pts = [tuple(end - bd.Vector(*explode_offset(move, 1.0)) + bd.Vector(*explode_offset(move, f / 20)))
               for f in range(21)]
        if sum(math.dist(p, q) for p, q in zip(pts, pts[1:])) > 1.3 * math.dist(pts[0], pts[-1]):
            continue  # it doubled back or was moved to another row to fit the sheet, so the line would not show how it fits
        flat = [screen(*project(p)) for p in pts]
        phase = 0.0
        for (x0, y0), (x1, y1) in zip(flat, flat[1:]):
            n = int(math.hypot(x1 - x0, y1 - y0) / 3) + 1
            for i in range(n):
                px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
                phase += math.hypot(x1 - x0, y1 - y0) / n
                if phase % 24 < 13 and not any(inside(px, py, r) for r in part_rects):
                    draw.point([(px, py), (px + 1, py), (px, py + 1)], fill=SOFT)

    for line in lines:
        draw.line([screen(*p) for p in line], fill=INK, width=2, joint="curve")

    # One balloon per item, on the instance with the most room round it.
    ink = image.load()

    def clear(cx: float, cy: float, r: float, taken: list) -> bool:
        if not (key_w + r < cx < WIDTH - r and 100 + r < cy < height - r - 60):
            return False
        if any(math.hypot(cx - x, cy - y) < 2 * r + 8 for x, y in taken):
            return False
        return all(ink[int(cx + dx), int(cy + dy)][0] > 200 for dx in range(-int(r), int(r) + 1, 4)
                   for dy in range(-int(r), int(r) + 1, 4))

    number_font, radius, taken = font(24, True), 25, []
    order = sorted(keys, key=lambda k: sum(item_key(n) == k for n in names))
    balloons = {}
    for key in order:
        found = None
        for distance in (50, 75, 105, 140, 185, 240, 310, 400, 520):
            for index, name in enumerate(names):
                if item_key(name) != key:
                    continue
                rect = part_rects[index]
                cx, cy = (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2
                for deg in (-45, -135, 45, 135, 0, 180, -90, 90, -20, -160, 20, 160, -65, -115, 65, 115):
                    a = math.radians(deg)
                    reach = min((rect[2] - rect[0]), (rect[3] - rect[1])) / 2
                    bx, by = cx + math.cos(a) * (reach + distance), cy + math.sin(a) * (reach + distance)
                    if clear(bx, by, radius, taken):
                        found = (bx, by, cx, cy)
                        break
                if found:
                    break
            if found:
                break
        if found is None:
            raise ValueError(f"no room for the balloon of {key}")
        taken.append(found[:2])
        balloons[key] = found

    # Number round the plate from left to right, so neighbours have near numbers.
    ordered = sorted(balloons, key=lambda k: (int(balloons[k][0] // 260), balloons[k][1]))
    for number, key in enumerate(ordered, 1):
        bx, by, cx, cy = balloons[key]
        d = math.hypot(cx - bx, cy - by)
        if d > radius:
            draw.line([(bx + (cx - bx) / d * radius, by + (cy - by) / d * radius), (cx, cy)], fill=INK, width=2)
            draw.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=INK)
        draw.ellipse([bx - radius, by - radius, bx + radius, by + radius], outline=INK, width=2, fill=PAPER)
        draw.text((bx, by), str(number), fill=INK, font=number_font, anchor="mm")

    draw.text((40, 40), "KEY", fill=INK, font=font(30, True))
    for i, key in enumerate(ordered):
        count = sum(item_key(n) == key for n in names)
        text = label(key) + (f"  (x{count})" if count > 1 else "")
        x, y = 40 + 490 * (i // rows), 100 + 34 * (i % rows)
        draw.text((x + 48, y), f"{i + 1}.", fill=INK, font=font(23), anchor="ra")
        draw.text((x + 60, y), text, fill=INK, font=font(23))
    draw.rectangle([20, 20, WIDTH - 20, height - 20], outline=INK, width=3)
    draw.text((key_w + (WIDTH - key_w) / 2, height - 90), title, fill=INK, font=font(38, True), anchor="mm")
    draw.text((key_w + (WIDTH - key_w) / 2, height - 48), NOTE, fill=INK, font=font(26), anchor="mm")
    image.save(sys.argv[2])
    print(f"{sys.argv[2]}: {image.size}, {len(names)} parts, {len(keys)} items")
    return 0


if __name__ == "__main__":
    sys.exit(main())
