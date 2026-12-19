"""Build 22 private, three-panel comparison sheets for the October 2016 D2J IPC."""
import argparse
import hashlib
import io
import json
import re
from pathlib import Path

import fitz
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[2]


def ink(im):
    box = im.convert("L").point(lambda v: 255 if v < 222 else 0).getbbox()
    if not box:
        raise ValueError("Empty panel")
    return im.crop(box)


def place(pdf, im, x, y, w, h):
    scale = min(w / im.width, h / im.height)
    width, height = im.width * scale, im.height * scale
    pdf.drawImage(ImageReader(im), x + (w-width)/2, y + (h-height)/2, width, height)


def sheets(reference, renders, target):
    if target.resolve().is_relative_to(ROOT):
        raise ValueError("The private PDF must stay outside Git")
    source = fitz.open(reference)
    revision = json.loads((renders / "revision.json").read_text())
    if len(source) != 66 or "PC-O-320-D2J" not in source[0].get_text():
        raise ValueError("Expected the 66-page PC-O-320-D2J")
    pdf = canvas.Canvas(str(target), pagesize=(1440, 790), pageCompression=1)
    pdf.setTitle("MEDIS | O-320-D2J | Private figure comparisons")
    files = sorted((ROOT / "engines/lycoming_o320_d2j/ipc/figures").glob("fig[0-9][0-9]-*.json"))
    assert len(files) == 22
    for n, path in enumerate(files, 1):
        fig = json.loads(path.read_text(encoding="utf8"))
        page = source[11 + 2*n]
        if not re.search(rf"Figure\s+{n}\b", page.get_text()) or fig["sourceLocator"]["figure"] != f"Figure {n}":
            raise ValueError(f"Check reference assignment for {n}")
        pdf.bookmarkPage(str(n))
        pdf.addOutlineEntry(fig["title"], str(n))
        pdf.setFillColorRGB(.04, .15, .23)
        pdf.rect(0, 695, 1440, 95, fill=1, stroke=0)
        pdf.setFillColorRGB(.48, .91, .82)
        pdf.setFont("Helvetica-Bold", 14)
        pdf.drawString(30, 758, f"MEDIS    /    O-320-D2J     +     ATA {fig['ataSection']}     /     IPC FIDELITY REVIEW")
        pdf.setFillColorRGB(1, 1, 1)
        pdf.setFont("Helvetica-Bold", 25)
        pdf.drawString(30, 719, fig["title"])
        pdf.drawRightString(1408, 719, f"{n:02} / 22")
        count = sum(row["modeled"] for row in fig["items"])
        for j, label in enumerate(["Assembled" if count else "Context only", "Exploded", "Lycoming reference"]):
            x = 25 + 466*j
            pdf.setFillColorRGB(.02, .37, .38)
            pdf.setFont("Helvetica-Bold", 17)
            pdf.drawString(x, 661, label)
            pdf.setFillColorRGB(.97, .98, .99)
            pdf.rect(x, 109, 454, 532, fill=1, stroke=0)
            if j == 2:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                im = Image.open(io.BytesIO(pix.tobytes("png")))
            elif j == 1 and not count:
                pdf.setFillColorRGB(.18, .27, .34)
                pdf.setFont("Helvetica", 16)
                pdf.drawCentredString(x+227, 380, "No modeled items to explode.")
                continue
            else:
                pose = ("assembled", "exploded")[j] if count else "context"
                im = ink(Image.open(renders / f"{n:02}-{pose}.png")).convert("RGB")
            place(pdf, im, x+9, 119, 436, 512)
        pdf.setFillColorRGB(.04, .15, .23)
        pdf.setFont("Helvetica-Bold", 15)
        pdf.drawString(28, 77, f"{count} of {len(fig['items'])} catalog rows mapped     /     {len(fig['visibleParts'])} active nodes     /     {revision['revision']}")
        pdf.drawRightString(1410, 77, f"PC-O-320-D2J    /    21 Oct 2016    /    PDF page {12+2*n}")
        pdf.setFont("Helvetica", 13)
        pdf.drawString(28, 49, "Technical Line views use the print orientation. Panels are fitted independently. Catalog mappings do not establish part identity or dimensional accuracy.")
        pdf.drawString(28, 25, "Private comparison only. Reference artwork belongs to its copyright holder. For educational review only. Do not use for maintenance or airworthiness.")
        pdf.showPage()
    pdf.save()
    source.close()
    with fitz.open(target) as check:
        assert len(check) == 22
    print(hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("reference", "renders", "target"):
        parser.add_argument(key, type=Path)
    sheets(**vars(parser.parse_args()))
