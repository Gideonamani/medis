"""Give a mesh that `web_glb_writer.add_cad_mesh` wrote the true surface directions of its CAD shape.

A GLB mesh without normals is shaded flat: every facet of a round barrel shows as a stripe. With the direction of the real surface at each
corner the light runs smoothly over the same triangles, while the edges between two CAD faces stay sharp, because each face has its own corners.

Its own file, so that a change here rebakes the accessories and not the engines, which export through `bd.export_gltf` and have normals.
"""

from __future__ import annotations

import math


def corner_normals(shape) -> list[tuple[float, float, float]]:
    """The outward unit normal at every corner of a shape already meshed, in the order `shape.tessellate` gives them (CAD axes).

    The very tip of a cone has no one direction; its corner gets that of one side.
    """
    from OCP.BRep import BRep_Tool
    from OCP.StdPrs import StdPrs_ToolTriangulatedShape
    from OCP.TopAbs import TopAbs_Orientation
    from OCP.TopLoc import TopLoc_Location

    out = []
    for face in shape.faces():
        place = TopLoc_Location()
        mesh = BRep_Tool.Triangulation_s(face.wrapped, place)
        StdPrs_ToolTriangulatedShape.ComputeNormals_s(face.wrapped, mesh)
        turn, flip = place.Transformation(), -1.0 if face.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED else 1.0
        for i in range(1, mesh.NbNodes() + 1):
            d = mesh.Normal(i).Transformed(turn)
            out.append((flip * d.X(), flip * d.Y(), flip * d.Z()))
    return out


def smooth(bake, mesh: int, shapes) -> None:
    """Write the normals of `shapes` onto mesh number `mesh`, which `bake.add_cad_mesh(shapes, …)` has just returned."""
    primitive = bake.doc["meshes"][mesh]["primitives"][0]
    normals = [(x, z, -y) for shape in shapes for x, y, z in corner_normals(shape)]        # the same axes as the positions
    corners = bake.doc["accessors"][primitive["attributes"]["POSITION"]]["count"]
    if len(normals) != corners:
        raise ValueError(f"{len(normals)} normals for {corners} corners")
    if any(not abs(math.hypot(*n) - 1.0) < 1e-6 for n in normals):
        raise ValueError("a corner has no surface direction")
    primitive["attributes"]["NORMAL"] = bake.accessor((v for n in normals for v in n), 3)
