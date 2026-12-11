"""Convert reviewed image traces to planar CAD coordinates at a known scale."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

Point = tuple[float, float]


def point_pair(values) -> Point:
    x, y = map(float, values)
    if not (math.isfinite(x) and math.isfinite(y)):
        raise ValueError("Sketch coordinates must be finite")
    return x, y


def unit(direction: Point) -> Point:
    length = math.hypot(*direction)
    if length == 0:
        raise ValueError("Sketch axis direction must have nonzero length")
    return direction[0] / length, direction[1] / length


@dataclass(frozen=True)
class Trace:
    name: str
    points_px: tuple[Point, ...]
    closed: bool


@dataclass(frozen=True)
class ImageSketch:
    origin_px: Point
    x_direction_px: Point
    y_direction_px: Point
    mm_per_px: float
    image_size_px: tuple[int, int]
    traces: dict[str, Trace]

    @classmethod
    def load(cls, path: Path) -> ImageSketch:
        return cls.from_document(json.loads(path.read_text()))

    @classmethod
    def from_document(cls, document: dict) -> ImageSketch:
        if document["schema"] != "image-sketch/v1":
            raise ValueError("Expected an image-sketch/v1 document")
        width, height = document["image_size_px"]
        if not all(isinstance(n, int) and n > 0 for n in (width, height)):
            raise ValueError("Image size must be a positive pixel pair")
        calibration = document["calibration"]
        x_dir = unit(point_pair(calibration["x_direction_px"]))
        y_dir = unit(point_pair(calibration["y_direction_px"]))
        if abs(sum(x * y for x, y in zip(x_dir, y_dir, strict=True))) > 1e-6:
            raise ValueError("Sketch axes must be orthogonal")
        a, b = [point_pair(values) for values in calibration["scale_segment_px"]]
        span_px = math.dist(a, b)
        span_mm = float(calibration["scale_mm"])
        if span_px <= 0 or span_mm <= 0 or not math.isfinite(span_mm):
            raise ValueError("Scale span must be positive in pixels and millimetres")
        traces = {}
        for entry in document["paths"]:
            name = entry["name"]
            closed = entry["closed"]
            points = tuple(point_pair(pair) for pair in entry["points_px"])
            if not name or name in traces or not isinstance(closed, bool):
                raise ValueError(f"Invalid or repeated trace name: {name!r}")
            if len(points) < (3 if closed else 2) or len(set(points)) != len(points):
                raise ValueError(f"Trace {name!r} needs distinct vertices and no repeated closure point")
            if any(not (0 <= x < width and 0 <= y < height) for x, y in points):
                raise ValueError(f"Trace {name!r} has a vertex outside the source crop")
            if closed:
                area2 = sum(x * ny - y * nx for (x, y), (nx, ny) in zip(points, points[1:] + points[:1]))
                if math.isclose(area2, 0.0, abs_tol=1e-9):
                    raise ValueError(f"Trace {name!r} encloses no area")
            traces[name] = Trace(name, points, closed)
        if not traces:
            raise ValueError("The sketch has no traces")
        return cls(point_pair(calibration["origin_px"]), x_dir, y_dir,
                   span_mm / span_px, (width, height), traces)

    def points_mm(self, name: str) -> tuple[Point, ...]:
        """Return points in the chosen sketch plane, in millimetres."""
        origin_x, origin_y = self.origin_px
        points = ((x - origin_x, y - origin_y) for x, y in self.traces[name].points_px)
        ux, uy = self.x_direction_px
        vx, vy = self.y_direction_px
        return tuple(((x * ux + y * uy) * self.mm_per_px, (x * vx + y * vy) * self.mm_per_px)
                     for x, y in points)
