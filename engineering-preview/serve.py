"""Read-only WSGI review origin. Serve a trusted viewer and one verified model, never PR HTML."""
import argparse
import hashlib
import io
import json
import mimetypes
import os
import re
import struct
import zlib
import urllib.request
import zipfile
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from wsgiref.simple_server import make_server

from review import MIB, REPO, TARGETS, Review, inspect_model

SITE = Path(__file__).resolve().parents[1] / "build/review-site"
API = f"https://api.github.com/repos/{REPO}"
HEADERS = [
    ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("Content-Security-Policy", "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; "
     "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
     "worker-src blob:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"),
]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    # Never forward the GitHub token to the signed storage URL.
    def http_error_302(self, req, fp, code, msg, headers):
        return fp

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


def github(path, download=False):
    req = urllib.request.Request(API + path, headers={"Authorization": "Bearer " + os.environ["REVIEW_TOKEN"]})
    with urllib.request.build_opener(NoRedirect).open(req, timeout=20) as response:
        if download:
            url = response.headers["Location"]
            if not url.startswith("https://"):
                raise ValueError("Invalid download")
            return url
        return json.load(response)


@lru_cache(maxsize=3)
def model(artifact_id, digest, mode):
    url = github(f"/actions/artifacts/{artifact_id}/zip", download=True)
    with urllib.request.urlopen(url, timeout=40) as response:
        archive = response.read(17 * MIB + 1)
    if len(archive) > 17 * MIB or "sha256:" + hashlib.sha256(archive).hexdigest() != digest:
        raise ValueError("Invalid archive")
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        if z.namelist() != ["model.glb.gz"] or z.infolist()[0].file_size > 16 * MIB:
            raise ValueError("Unexpected review files")
        data = z.read("model.glb.gz")
    return data, inspect_model(data, mode)


def live(review, status_only):
    review.check_pr(github(f"/pulls/{review.pr}"))
    run = github(f"/actions/runs/{review.run}")
    review.check_run(run)
    entries = github(f"/actions/runs/{review.run}/artifacts")["artifacts"]
    item = review.select(entries, datetime.now(timezone.utc))
    if status_only:
        return b"", {}
    data, info = model(item["id"], item["digest"], review.mode)
    return data, dict(**info, expires=item["expires_at"], requested=run["created_at"])


def application(environ, start_response, resolve=live):
    def send(data, mime, status="200 OK"):
        start_response(status, HEADERS + [("Content-Type", mime), ("Content-Length", str(len(data)))])
        return [data]

    path = environ["PATH_INFO"]
    if environ["REQUEST_METHOD"] == "GET":
        if path == "/healthz":
            # Render polls this route. Never spend GitHub API quota or expose a model here.
            if (os.getenv("REVIEW_TOKEN") and (SITE / "review.html").is_file()
                    and any((SITE / "assets").glob("review-*.js"))):
                return send(b"ready", "text/plain")
            return send(b"unavailable", "text/plain", "503 Service Unavailable")
        if re.fullmatch(r"/assets/[a-zA-Z0-9_.-]+", path):
            file = SITE / path[1:]
            if file.is_file():
                return send(file.read_bytes(), mimetypes.guess_type(path)[0] or "application/octet-stream")
        directory, _, name = path.rpartition("/")
        if name in ("", "review.json", "model.glb.gz", "status"):
            try:
                review = Review.parse(directory + "/")
                if not name:
                    return send((SITE / "review.html").read_bytes(), "text/html;charset=utf-8")
                data, info = resolve(review, name == "status")
                if name == "review.json":
                    manifest = dict(**vars(review), name=TARGETS[review.target], **info)
                    return send(json.dumps(manifest).encode(), "application/json")
                return send(data, "application/octet-stream")
            except (LookupError, TypeError, ValueError, OSError, EOFError, RecursionError,
                    struct.error, zlib.error, zipfile.BadZipFile):
                return send(b"Review unavailable", "text/plain", "410 Gone")
    return send(b"Not found", "text/plain", "404 Not Found")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not os.getenv("REVIEW_TOKEN"):
        parser.error("Set REVIEW_TOKEN for read-only access to Actions and pull requests")
    with make_server("127.0.0.1", args.port, application) as server:
        server.serve_forever()
