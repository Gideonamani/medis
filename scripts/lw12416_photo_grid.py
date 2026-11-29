"""Generate annotated photo grids and record reconstructed LW12416 landmarks.

Inputs are the archived, EXIF-normalized eBay 14DA0 and Gibson photographs.
Gibson views are resized to a working height of 1000 px before picking points.
The resulting CSV keeps the working pixels and the normalized view coordinates.
"""
import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

BRIGHT = (70, 235, 225, 155)
GOLD = (255, 199, 90, 255)
INK = (10, 26, 38, 238)
FONT_PATH = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

# Gasket plane lines and near-lip traces are picked on the two lateral photos.
# Ref. 619, SSP-1776-5 Part I §II (Chart G) gives a .6246–.6261 in bore.
SUPPORT_ID = .62535 * 25.4
SHAFT_VIEWS = {
    "shaft_a": {
        "file": "lw12416_14da0_rocker.jpg",
        "datum": [(151, 275), (570, 272)],
        "crown": (320, 183),
        "crop": (137, 130, 648, 336),
        "trace": [(294, 238), (299, 226), (309, 220), (321, 221), (331, 228),
                  (338, 240), (338, 251), (332, 260), (323, 266), (312, 266),
                  (302, 260), (295, 250)],
        "fin_sample": (453, 489),
        "fin_top": [450, 466, 482, 498, 514, 529],
        "fin_base": [560, 575, 590, 605, 619, 634, 648, 662],
    },
    "shaft_b": {
        "file": "lw12416_14da0_side.jpg",
        "datum": [(244, 209), (612, 196)],
        "crown": (464, 106),
        "crop": (223, 65, 642, 258),
        "trace": [(435, 163), (441, 150), (452, 143), (465, 144), (476, 151),
                  (483, 161), (484, 173), (478, 184), (468, 193), (454, 194),
                  (444, 188), (436, 176)],
        "fin_sample": (288, 341),
        "fin_top": [268, 287, 307, 325, 344, 362, 380, 398],
        "fin_base": [483, 499, 514, 530, 545, 560, 575, 590, 605, 619],
    },
}

# On the overhauled Gibson head the two clean, exposed guide IDs have visible rims.
GUIDE_TRACES = {
    "V1": (.4045 * 25.4, [(209, 502), (213, 494), (223, 489), (233, 489),
                          (241, 494), (246, 503), (246, 513), (242, 520),
                          (234, 526), (226, 526), (217, 522), (211, 514)]),
    "V2": (.499 * 25.4, [(431, 512), (435, 503), (445, 495), (457, 494),
                         (468, 500), (475, 507), (478, 518), (477, 528),
                         (468, 538), (457, 542), (445, 539), (437, 532),
                         (431, 521)]),
}

# W is the apparent width of the marked rim or the outer fin banks. T/B
# are gasket face screws, which set the midline only in the end-on views.
VIEWS = {
    "box_ebay": {
        "file": "lw12416_14da0_mark.jpg", "rotate": 180, "crop": (83, 125, 667, 650),
        "width": [(116, 354), (606, 348)], "midline": [(360, 206), (371, 610)],
        "points": {
            "S1": (260, 292), "S2": (465, 285), "V1": (276, 519), "V2": (473, 510),
            "E1": (229, 399), "E2": (507, 397),
            "F1": (360, 206), "F2": (164, 331), "F3": (565, 323),
            "F4": (186, 542), "F5": (552, 531), "F6": (371, 610),
        },
    },
    "box_gibson": {
        "file": "gibson_04.jpg", "crop": (30, 105, 732, 764),
        "width": [(52, 530), (614, 551)], "midline": [(353, 160), (326, 675)],
        "points": {
            "S1": (235, 252), "S2": (462, 259), "V1": (228, 507), "V2": (454, 518),
            "E1": (168, 350), "E2": (513, 350),
            "F1": (353, 160), "F2": (114, 273), "F3": (579, 295),
            "F4": (87, 544), "F5": (577, 569), "F6": (326, 675),
        },
    },
    "ports_ebay": {
        "file": "lw12416_14da0_multi.jpg", "crop": (93, 214, 660, 726),
        "width": [(139, 503), (630, 489)], "baseline": [(227, 416), (486, 411)],
        "points": {
            "P1": (227, 416), "P2": (486, 411), "G": (356, 505),
            "L1": (253, 330), "L2": (206, 493), "R1": (452, 328), "R2": (519, 494),
            "J": (377, 702),
        },
    },
    "ports_gibson": {
        "file": "gibson_02.jpg", "crop": (85, 78, 640, 522),
        "width": [(115, 371), (613, 375)], "baseline": [(217, 235), (471, 237)],
        "points": {
            "P1": (217, 235), "P2": (471, 237), "G": (348, 326),
            "L1": (246, 151), "L2": (183, 321), "R1": (428, 145), "R2": (515, 317),
            "J": (353, 509),
        },
    },
    "shrouds_ebay": {
        "file": "lw12416_14da0_bore.jpg", "crop": (120, 213, 595, 642),
        "width": [(151, 331), (562, 359)], "baseline": [(169, 245), (558, 237)],
        "points": {"S1": (303, 324), "S2": (450, 317), "G": (375, 472), "J": (377, 616)},
    },
    "shrouds_gibson": {
        "file": "gibson_03.jpg", "crop": (72, 23, 618, 530),
        "width": [(95, 376), (594, 385)], "baseline": [(138, 70), (570, 43)],
        "points": {"S1": (264, 130), "S2": (448, 129), "G": (356, 338), "J": (362, 510)},
    },
}


def load_photo(source, name, rotate=0):
    im = ImageOps.exif_transpose(Image.open(source / name)).convert("RGB")
    if name.startswith("gibson_"):
        im.thumbnail((850, 1000), Image.Resampling.LANCZOS)
    if rotate:
        im = im.rotate(rotate)
    return im


def unit(vector):
    return vector / np.linalg.norm(vector)


def axes(pair, *, midline=False):
    first, second = (np.array(p, dtype=float) for p in pair)
    origin = (first + second) / 2
    if midline:
        up = unit(first - second)
        right = np.array([-up[1], up[0]])
    else:
        right = unit(second - first)
        up = np.array([right[1], -right[0]])
    return origin, right, up


def to_local(point, origin, right, up):
    delta = point - origin
    return [float(np.dot(delta, right)), float(np.dot(delta, up))]


def fit_circle(trace, diameter):
    center, measured_axes, angle = cv2.fitEllipse(np.asarray(trace, dtype=np.float32))
    return {
        "center": center, "axes_px": measured_axes, "angle_deg": angle,
        "nominal_mm": diameter, "mm_per_px": diameter / max(measured_axes),
    }


def grid(image, origin, right, up, pitch, half_count=22):
    overlay = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(overlay)
    span = 1800
    for index in range(-half_count, half_count + 1):
        color = BRIGHT if index else (110, 250, 237, 233)
        width = 1 if index else 2
        for axis_a, axis_b in [(right, up), (up, right)]:
            anchor = origin + index * pitch * axis_a
            a, b = (tuple(anchor - span * axis_b), tuple(anchor + span * axis_b))
            draw.line([a, b], fill=color, width=width)
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def mark(draw, point, tag, font, *, offset=(7, -20)):
    x, y = point
    draw.ellipse((x - 5, y - 5, x + 5, y + 5), outline=GOLD, width=2)
    draw.point((x, y), fill=GOLD)
    draw.text((x + offset[0], y + offset[1]), tag, font=font, fill=GOLD,
              stroke_width=2, stroke_fill=INK)


def draw_contour(draw, points):
    draw.line([*points, points[0]], fill=(255, 204, 104, 244), width=2, joint="curve")


def generate(source, out):
    font = ImageFont.truetype(FONT_PATH, 16)
    measures = {}
    rows = []
    for name, view in SHAFT_VIEWS.items():
        im = load_photo(source, view["file"])
        origin, right, up = axes(view["datum"])
        fitted = fit_circle(view["trace"], SUPPORT_ID)
        px_per_mm = 1 / fitted["mm_per_px"]
        box = view["crop"]
        chart = grid(im, origin, right, up, 5 * px_per_mm)
        draw = ImageDraw.Draw(chart)
        draw.line(view["datum"], fill=(105, 252, 242, 255), width=3)
        draw_contour(draw, view["trace"])
        marks = [("Axis", fitted["center"]), ("Crown", view["crown"])]
        for label, xy in marks:
            mark(draw, xy, label, font)
        chart.crop(box).convert("RGB").save(out / (name + ".png"))
        fins = im.copy()
        fin_draw = ImageDraw.Draw(fins)
        left, right_x = view["fin_sample"]
        for group, color in [("fin_top", BRIGHT), ("fin_base", GOLD)]:
            for height in view[group]:
                fin_draw.line((left, height, right_x, height), fill=color[:3], width=2)
        fins.crop((110, 175, 660, 760)).save(out / (name + "_fin_samples.png"))
        result = fitted | {
            "axis_above_face_mm": to_local(fitted["center"], origin, right, up)[1] / px_per_mm,
            "crown_above_face_mm": to_local(view["crown"], origin, right, up)[1] / px_per_mm,
            "fin_pitch_upper_px": float(np.median(np.diff(view["fin_top"]))),
            "fin_pitch_lower_px": float(np.median(np.diff(view["fin_base"]))),
            "fin_top_edges_px": view["fin_top"],
            "fin_base_edges_px": view["fin_base"],
        }
        result["relative_lower_pitch"] = result["fin_pitch_lower_px"] / result["fin_pitch_upper_px"]
        measures[name] = result
        for label, pt in marks:
            u, v = to_local(pt, origin, right, up)
            rows.append((name, label, *pt, u / px_per_mm, v / px_per_mm, "local projected mm"))

    guides = {key: fit_circle(points, diameter) for key, (diameter, points) in GUIDE_TRACES.items()}
    guide_pitch = float(np.linalg.norm(np.subtract(guides["V1"]["center"], guides["V2"]["center"])))
    mean_scale = float(np.mean([g["mm_per_px"] for g in guides.values()]))
    measures["gibson_guides"] = {
        "guide_fits": guides, "distance_px": guide_pitch,
        "pair_spacing_guide_plane_mm": guide_pitch * mean_scale,
        "spread_mm": [guide_pitch * min(g["mm_per_px"] for g in guides.values()),
                      guide_pitch * max(g["mm_per_px"] for g in guides.values())],
    }

    for name, view in VIEWS.items():
        im = load_photo(source, view["file"], view.get("rotate", 0))
        is_box = "midline" in view
        origin, right, up = axes(view["midline"] if is_box else view["baseline"], midline=is_box)
        left, right_edge = view["width"]
        width = float(np.dot(np.subtract(right_edge, left), right))
        point_map = dict(view["points"])
        if name == "box_gibson":
            point_map.update({key: val["center"] for key, val in guides.items()})
        chart = grid(im, origin, right, up, width / 10)
        draw = ImageDraw.Draw(chart)
        for tag, pt in point_map.items():
            mark(draw, pt, tag, font)
        if name == "box_gibson":
            for _, sides in GUIDE_TRACES.values():
                draw_contour(draw, sides)
        chart.crop(view["crop"]).convert("RGB").save(out / (name + ".png"))
        result = {
            "projected_width_px": width,
            "norm_points": {tag: [axis / width for axis in to_local(pt, origin, right, up)]
                            for tag, pt in point_map.items()},
        }
        pts = result["norm_points"]
        if "S1" in pts:
            result["receiver_spacing_over_width"] = abs(pts["S2"][0] - pts["S1"][0])
        if is_box:
            result["valve_spacing_over_width"] = abs(pts["V2"][0] - pts["V1"][0])
            result["receiver_midline_height_over_width"] = (pts["S1"][1] + pts["S2"][1]) / 2
            result["valve_midline_height_over_width"] = (pts["V1"][1] + pts["V2"][1]) / 2
        if "P1" in pts:
            result["port_spacing_over_width"] = abs(pts["P2"][0] - pts["P1"][0])
            result["plug_below_ports_over_width"] = -pts["G"][1]
            result["stud_axis_from_down_deg"] = [
                float(np.degrees(np.arctan2(pts[a][0] - pts[b][0], pts[b][1] - pts[a][1])))
                for a, b in (("L2", "L1"), ("R2", "R1"))
            ]
        measures[name] = result
        for label, pt in point_map.items():
            rows.append((name, label, *pt, *pts[label], "fraction of apparent width W"))

    (out / "measurements.json").write_text(json.dumps(measures, indent=2) + "\n")
    with (out / "landmarks.csv").open("w", newline="") as table:
        writer = csv.writer(table)
        writer.writerow(["view", "landmark", "pixel_x", "pixel_y", "u", "v", "coordinate_unit"])
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Folder of original reference photos")
    parser.add_argument("out", type=Path, help="Output folder for grids and measurement data")
    options = parser.parse_args()
    options.out.mkdir(parents=True, exist_ok=True)
    generate(options.source, options.out)


if __name__ == "__main__":
    main()
