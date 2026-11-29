"""Compare reopened STEP silhouettes on a fixed photograph using known datums."""

import argparse
import json
from pathlib import Path

import build123d as bd
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_erosion, distance_transform_edt
from OCP.BRepCheck import BRepCheck_Analyzer


def registration(model, photo):
    """Fit a rotation, uniform scale and translation, with no reflections."""
    source = np.asarray(model, dtype=float)
    target = np.asarray(photo, dtype=float)
    x, y = source.T
    design = np.empty((2 * len(source), 4))
    design[::2] = np.column_stack((x, -y, np.ones(len(x)), np.zeros(len(x))))
    design[1::2] = np.column_stack((y, x, np.zeros(len(x)), np.ones(len(x))))
    (a, b, offset_x, offset_y), _, rank, _ = np.linalg.lstsq(design, target.ravel(), rcond=None)
    if rank < 4:
        raise ValueError("Registration needs distinct datum centers")
    rotation = np.array([[a, b], [-b, a]])
    offset = np.array([offset_x, offset_y])
    return lambda points: np.asarray(points) @ rotation + offset


def project(solid, transform, size):
    vertices, triangles = solid.tessellate(.10)
    vertices = np.array([tuple(vertex) for vertex in vertices])
    # +Z face, viewed with +X downward and +Y to the right.
    pixels = transform(np.column_stack((vertices[:, 1], vertices[:, 0])))
    mask = Image.new("1", size)
    shaded = Image.new("RGB", size, "white")
    shape_draw = ImageDraw.Draw(mask)
    shade_draw = ImageDraw.Draw(shaded)
    face_z = solid.bounding_box().max.Z
    for indices in sorted(triangles, key=lambda t: vertices[list(t), 2].mean()):
        indices = list(indices)
        points = [tuple(xy) for xy in pixels[indices]]
        first, second, third = vertices[indices]
        normal = np.cross(second - first, third - first)
        magnitude = np.linalg.norm(normal)
        if magnitude < 1e-10:
            continue
        brightness = int(125 + 69 * abs(normal[2]) / magnitude)
        if vertices[indices, 2].mean() > face_z - .2:
            brightness = 220
        shape_draw.polygon(points, fill=1)
        shade_draw.polygon(points, fill=(brightness, brightness, brightness - 4))
    return np.array(mask), shaded


def measure(ref, cad):
    intersection = (ref & cad).sum()
    ref_edge = ref & ~binary_erosion(ref)
    cad_edge = cad & ~binary_erosion(cad)
    if not ref_edge.any() or not cad_edge.any():
        raise ValueError("Comparison needs two visible boundaries")
    edge_distance = (distance_transform_edt(~ref_edge)[cad_edge].mean()
                     + distance_transform_edt(~cad_edge)[ref_edge].mean()) / 2
    return float(intersection / (ref | cad).sum()), float(edge_distance)


def overlay(ref, cad):
    image = np.full((*ref.shape, 3), 255, dtype=np.uint8)
    image[ref & cad] = (224, 225, 229)
    image[ref & ~cad] = (210, 61, 65)
    image[cad & ~ref] = (4, 153, 179)
    return Image.fromarray(image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("photo", type=Path)
    parser.add_argument("mask", type=Path, help="Approved, binary foreground mask at final photo size")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plan = json.loads(args.manifest.read_text())
    photo = Image.open(args.photo).convert("RGB")
    ref = np.asarray(Image.open(args.mask).convert("L")) > 127
    if ref.shape != (photo.height, photo.width):
        raise ValueError("Photo and mask must share a fixed pixel frame")
    width, height = photo.size
    crop = tuple(plan.get("crop", (0, 0, width, height)))
    cropped_width, cropped_height = crop[2] - crop[0], crop[3] - crop[1]
    sheet = Image.new("RGB", (3 * cropped_width, len(plan["models"]) * (cropped_height + 48)), "white")
    font = ImageFont.load_default(size=15)
    draw = ImageDraw.Draw(sheet)
    results = {}
    target = np.asarray(plan["photo_datums"])
    for row, entry in enumerate(plan["models"]):
        model_path = args.manifest.parent / entry["step"]
        solid = bd.import_step(model_path).solids()[entry["solid_index"]]
        datums = np.asarray(entry["datums_xy"])[:, [1, 0]]
        transform = registration(datums, target)
        cad, shaded = project(solid, transform, photo.size)
        iou, distance = measure(ref, cad)
        checks = np.asarray(entry["check_xy"])[:, [1, 0]]
        bore_error = np.linalg.norm(transform(checks) - plan["photo_check"], axis=1)
        valid = BRepCheck_Analyzer(solid.wrapped, True).IsValid()
        exact = BRepCheck_Analyzer(solid.wrapped, True, False, True).IsValid()
        title = entry["name"]
        results[title] = {
            "outline_iou": round(iou, 4), "mean_edge_distance_px": round(distance, 2),
            "registration_residual_px": np.linalg.norm(transform(datums) - target, axis=1).round(2).tolist(),
            "check_landmark_errors_px": bore_error.round(2).tolist(), "valid": valid, "exact_curve_valid": exact,
        }
        top = row * (cropped_height + 48)
        draw.text((10, top + 7), f"{title}   |   IoU {iou:.3f}   |   mean boundary distance {distance:.1f} px", font=font, fill="#172639")
        for column, (image, label) in enumerate(zip((photo, overlay(ref, cad), shaded), ("Hardware", "Reference red / CAD cyan", "Reopened STEP"))):
            left = column * cropped_width
            draw.text((left + 10, top + 27), label, font=font, fill="#172639")
            sheet.paste(image.crop(crop), (left, top + 47))
    sheet.save(args.output)
    args.output.with_suffix(".json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
