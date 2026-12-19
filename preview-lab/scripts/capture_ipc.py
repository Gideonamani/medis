"""Capture the built Preview Lab in offline Chrome. Write only outside the checkout."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

LAB = Path(__file__).resolve().parents[1]
DIST = LAB / "dist"
ENGINE = "lycoming-o320-d2j"


def local(route):
    url = urlparse(route.request.url)
    path = (DIST / (url.path.lstrip("/") or "index.html")).resolve()
    if url.hostname == "localhost" and path.is_relative_to(DIST) and path.is_file():
        route.fulfill(path=path)
    else:
        route.abort()


def capture(out):
    if out.is_relative_to(LAB.parent):
        raise ValueError("Use a private output directory outside Git")
    out.mkdir(parents=True, exist_ok=True)
    models = json.loads((LAB / "registry/models.json").read_text(encoding="utf8"))["models"]
    entry = next(m for m in models if m["id"] == ENGINE)
    asset = entry["asset"]
    digest = hashlib.sha256((DIST / "assets/models" / asset["file"]).read_bytes()).hexdigest()
    if digest != asset["sha256"]:
        raise ValueError("Staged GLB differs from registry")
    figures = sorted((LAB.parent / "engines/lycoming_o320_d2j/ipc/figures").glob("fig[0-9][0-9]-*.json"))
    assert len(figures) == 22
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 2080, "height": 1400})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*", local)
        for n, file in enumerate(figures, 1):
            fig = json.loads(file.read_text(encoding="utf8"))
            assert fig["sourceLocator"]["figure"] == f"Figure {n}"
            key = fig["figureId"]
            url = f"http://localhost/#/ipc/{ENGINE}/{key}?style=technical&explode=0&context=0&callouts=0&leaders=0"
            page.goto(url)
            page.wait_for_selector("[data-ipc-loading].hidden", state="attached", timeout=90000)
            page.wait_for_function("id => document.querySelector('[data-ipc-figure-select]').value === id", arg=key)
            if n == 1:
                page.add_style_tag(content=".ipc-stage > :not(.ipc-canvas-host){visibility:hidden!important}")
            # Keep the print direction and target. Back off equally for both poses
            # so displaced parts outside the default print frame remain visible.
            page.locator("[data-ipc-canvas-host] canvas").hover()
            page.mouse.wheel(0, 1200)
            page.wait_for_timeout(250)
            for pose in ("assembled", "exploded") if fig["visibleParts"] else ("context",):
                if pose != "context":
                    page.locator(f"[data-ipc-snap-{pose}]").evaluate("el => el.click()")
                page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(() => done(true)))))")
                path = out / f"{n:02}-{pose}.png"
                page.locator("[data-ipc-canvas-host]").screenshot(path=path, timeout=60000)
                with Image.open(path) as im:
                    lo, hi = im.convert("L").getextrema()
                    if hi - lo < 30:
                        raise ValueError(f"Empty render {path}")
                    bounds = im.convert("L").point(lambda x: 255 if x < 210 else 0).getbbox()
                    if not bounds or min(bounds[0], bounds[1], im.width - bounds[2], im.height - bounds[3]) < 6:
                        raise ValueError(f"Check print framing for {path}")
                    if pose == "exploded":
                        with Image.open(out / f"{n:02}-assembled.png") as first:
                            if not ImageChops.difference(im.convert("RGB"), first.convert("RGB")).getbbox():
                                raise ValueError(f"Review unchanged pose {n}")
                if errors:
                    raise RuntimeError(errors)
                print(path.name, flush=True)
        browser.close()
    (out / "revision.json").write_text(json.dumps({"revision": entry["revision"], "sha256": digest}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    capture(parser.parse_args().output.resolve())
