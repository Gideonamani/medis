"""Reproduce the Dec 2026 D2J ledger using manual grades in the audit report."""
import argparse
import csv
import gzip
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "docs/engines/lycoming_o320_d2j/IPC_FIDELITY_AUDIT.md"
HARDWARE = {
    1: [3, 4, 5, 7, 8, 10],
    2: list(range(2, 14)),
    4: [2, 7, 8],
    5: [3, 4, 6, 7],
    6: [i for i in range(1, 19) if i != 3],
    7: [3, 4],
    8: [8, 9, 14, 15, 16],
    9: [16, 17, 18],
    10: [8, 11, 12],
    11: [3],
    12: [3, 6, 7, 8],
    14: [4, 5, 8, 9, 10, 11, 12],
    15: [3, 4, 5, 6],
    16: [6, 7, 9, 10, 11, 12, 13],
    17: [3, 4, 5],
    18: [3, 4, 5, 9, 12, 15, 16, 17],
    19: [8, 9, 10, 11, 12, 14],
    20: [3, 4, 5],
    21: [2, 10, 11, 13],
    22: [2, 3, 4, 5],
}


def classify(n, item):
    key = (n, item["itemNumber"])
    if key in {(3, 11), (9, 18), (9, 20)}:
        return "RT only", "Outside denominator"
    if key == (16, 3):
        return "Kit parent", "Outside denominator"
    kind = "Hardware" if key[1] in HARDWARE.get(n, []) else "Functional"
    if not item["modeled"]:
        return kind, "Unmapped " + kind.lower()
    if item.get("fidelity") in {"variant", "substitute"}:
        return kind, "Variant / substitute"
    token = re.compile(r"(?<![A-Za-z0-9])" + re.escape(item["partNumber"]) + r"(?![A-Za-z0-9])")
    if item.get("fidelity") or not any(token.search(x) for x in item["glbNodeIds"]):
        return kind, "Verify P/N"
    return kind, "P/N label agrees"


def score(reference, output):
    if output.resolve().is_relative_to(ROOT):
        raise ValueError("Write the ledger outside Git")
    report = REPORT.read_text(encoding="utf8")
    figures = sorted((ROOT / "engines/lycoming_o320_d2j/ipc/figures").glob("fig[0-9][0-9]-*.json"))
    model = ROOT / "preview-lab/dist/assets/models/lycoming-o320-d2j-operating-internals-bd241ab.glb.gz"
    raw = gzip.decompress(model.read_bytes())
    if hashlib.sha256(raw).hexdigest() not in report or hashlib.sha256(reference.read_bytes()).hexdigest() not in report:
        raise ValueError("Artifact differs from this audit. Review the baseline before scoring.")
    length = struct.unpack_from("<I", raw, 12)[0]
    nodes = {v.get("name") for v in json.loads(raw[20:20+length])["nodes"]}
    rows = []
    total = Counter()
    with fitz.open(reference) as source:
        for n, path in enumerate(figures, 1):
            fig = json.loads(path.read_text(encoding="utf8"))
            cells = next(line for line in report.splitlines() if line.startswith(f"| {n} |")).split("|")
            shape = int(cells[4].strip().split("/")[0])
            note = next(line for line in report.splitlines() if line.startswith(f"{n}. **")).split("** — ")[1]
            c = Counter()
            page = source[12 + 2*n].get_text()
            for item in fig["items"]:
                pn = item["partNumber"]
                ids = item["glbNodeIds"]
                if pn not in page or not nodes.issuperset(ids):
                    raise ValueError(f"Check {n} / {pn}")
                kind, status = classify(n, item)
                c[kind] += 1
                c["mapped"+kind] += item["modeled"]
                c[status] += 1
                c["modeled"] += item["modeled"]
                rows.append([n, item["itemNumber"], pn, item["qtyPerAssy"], kind, status,
                             " | ".join(ids), 12+2*n, 13+2*n, cells[3].strip(), note])
            total.update(c)
            fraction = c["mappedFunctional"] / c["Functional"]
            evidence = (c["P/N label agrees"] + .5*c["Verify P/N"]) / max(c["modeled"], 1)
            value = round(35*shape/4 + 40*fraction + 25*evidence, 1)
            tier = "B" if c["Variant / substitute"] else "A" if fraction == 1 and shape >= 3 else "C"
            ratios = [f"{c['mapped'+k]}/{c[k]}" if c[k] else "—" for k in ("Functional", "Hardware")]
            expected = [tier, f"{shape}/4", *ratios, f"{evidence:.0%}", f"{value:.1f}"]
            if expected != [x.strip() for x in cells[3:9]]:
                raise ValueError(f"Report mismatch on Figure {n}, expected {expected}")
    if len(figures) != 22 or len(rows) != 249 or total["modeled"] != 110:
        raise ValueError("Check the manifest baseline")
    with output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Figure", "Item", "P/N", "Quantity", "Class", "Screening result", "GLB IDs",
                         "Diagram PDF page", "List PDF page", "Tier", "Figure finding"])
        writer.writerows(rows)
    print(total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    score(**vars(parser.parse_args()))
