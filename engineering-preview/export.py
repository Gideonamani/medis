"""Export one review target. Run offline, inside the candidate tree. No registry, releases or thumbnails."""
import argparse
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import bake_pa24_installation_story as pa24
from export_web import load_budget, optimize, summary
from web_glb import load_glb, merge_mesh_primitives, pack_glb


def cowling(raw: Path) -> None:
    import build123d as bd
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_installation as installation
    from web_finishes import export_raw_glb

    # The same labels and per-part deflections as the installed cowling, without building the engine.
    parts = installation._relabel(installation.CW.pa24_cowling_components(), installation.PREFIX_COWLING)
    export_raw_glb(bd.Compound(label="PA24_cowling", children=parts), raw, 0.45, 0.35, finer=pa24.FINER)


def static_mesh(raw: Path, out: Path) -> None:
    doc, data = load_glb(raw)
    data = merge_mesh_primitives(doc, data)
    # Mirror installation_story.bake_clips naming without computing any motion.
    seen: dict[str, int] = {}
    for node in doc["nodes"]:
        node.pop("extras", None)
        if "mesh" in node:
            base = pa24.part_id(node["name"])
            seen[base] = seen.get(base, 0) + 1
            node["name"] = base if seen[base] == 1 else f"{base}_{seen[base]}"
    source = out / "static.glb"
    source.write_bytes(pack_glb(doc, data))
    report = optimize(source, out, "model", budget=load_budget())
    print(summary("model", report))
    if report["budget_violations"]:
        raise ValueError(report["budget_violations"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("pa24", "pa24-cowling"))
    parser.add_argument("--approved-motion", action="store_true", help="only after static review at this SHA")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.approved_motion:
        if args.target != "pa24":
            parser.error("The work-in-progress cowling is static only")
        # Use the same contract and motion checks as the installation bake.
        import subprocess
        subprocess.run([sys.executable, "scripts/bake_pa24_installation_story.py",
                        "--out", str(out), "--name", "model"], check=True)
        return
    raw = out / "model.raw.glb"
    (cowling if args.target == "pa24-cowling" else pa24.export_source_glb)(raw)
    static_mesh(raw, out)


if __name__ == "__main__":
    main()
