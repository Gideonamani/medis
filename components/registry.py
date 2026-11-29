"""Read and validate library records independently of build123d."""

from __future__ import annotations

import importlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE_RE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
DIGEST_RE = re.compile(r"[0-9a-f]{64}")
COMMIT_RE = re.compile(r"[0-9a-f]{40}")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class Library:
    def __init__(self, root: Path = ROOT):
        self.root = root
        self.variants = {}
        self.releases = {}
        self.configurations = {}
        for path in sorted((root / "components").rglob("variant.json")):
            record = read_json(path)
            identity = record["id"]
            if identity in self.variants:
                raise ValueError(f"Duplicate variant ID: {identity}")
            if identity != f"{record['manufacturer_id']}:{record['part_number']}":
                raise ValueError(f"{path} has an inconsistent variant ID")
            self.variants[identity] = record
            releases = {}
            for release_path in sorted((path.parent / "releases").glob("*.json")):
                release = read_json(release_path)
                version = release["version"]
                if (not RELEASE_RE.fullmatch(version) or release_path.stem != version
                        or release["variant_id"] != identity):
                    raise ValueError(f"Invalid release identity in {release_path}")
                if not COMMIT_RE.fullmatch(release["source_commit"]):
                    raise ValueError(f"Release {identity}@{version} needs a full source commit SHA")
                if not (root / release["build_entrypoint"]).is_file():
                    raise ValueError(f"Missing CAD entry point for {identity}@{version}")
                if not release["artifacts"] or not release["drive_folder_id"]:
                    raise ValueError(f"Missing publication artifacts for {identity}@{version}")
                for asset in release["artifacts"].values():
                    if not asset["drive_id"] or not DIGEST_RE.fullmatch(asset["sha256"]):
                        raise ValueError(f"Invalid Drive file reference for {identity}@{version}")
                releases[version] = release
            self.releases[identity] = releases
            if (record["model_status"] == "modeled") != bool(releases):
                raise ValueError(f"Model status and release inventory differ for {identity}")
        for path in sorted((root / "engines").glob("*/configurations/*.json")):
            configuration = read_json(path)
            key = (configuration["engine_id"], configuration["id"])
            if key in self.configurations:
                raise ValueError(f"Duplicate engine configuration: {key}")
            if configuration["engine_id"] != path.parent.parent.name or not configuration["sources"]:
                raise ValueError(f"Invalid engine or missing source in {path}")
            for station, assignment in configuration["stations"].items():
                identity, version = assignment["variant_id"], assignment["release"]
                if identity not in self.variants:
                    raise ValueError(f"{key} {station} points to unknown variant {identity}")
                if version is None and self.variants[identity]["model_status"] != "catalog_only":
                    raise ValueError(f"{key} {station} needs a release pin")
                if version is not None and version not in self.releases[identity]:
                    raise ValueError(f"{key} {station} points to missing release {identity}@{version}")
            self.configurations[key] = configuration

    def variant(self, query: str) -> dict:
        normalized = query.casefold()
        exact = [r for r in self.variants.values() if normalized == r["id"].casefold()]
        if exact:
            return exact[0]
        matches = [
            r for r in self.variants.values()
            if normalized in {number.casefold() for number in [r["part_number"], *r["aliases"]]}
        ]
        if len(matches) == 1:
            return matches[0]
        if matches:
            raise ValueError("Ambiguous part number. Use a qualified ID: " + ", ".join(r["id"] for r in matches))
        raise ValueError(f"Unknown component variant {query!r}")

    def installation(self, engine: str, config: str, station: str | None) -> dict:
        key = (engine, config)
        if key not in self.configurations:
            available = ", ".join(c for e, c in self.configurations if e == engine)
            raise ValueError(f"Unknown configuration {config!r} for {engine!r}. Available: {available or 'none'}")
        configuration = self.configurations[key]
        if station is not None and station not in configuration["stations"]:
            raise ValueError(f"Unknown station {station!r} in {config}")
        assignments = {
            name: {
                **assignment,
                "variant": self.variants[assignment["variant_id"]]["model"],
                "model_status": self.variants[assignment["variant_id"]]["model_status"],
            }
            for name, assignment in configuration["stations"].items()
            if station is None or name == station
        }
        return {**configuration, "stations": assignments}

    def used_in(self, query: str) -> dict:
        record = self.variant(query)
        uses = [
            {"engine_id": engine, "configuration_id": config, "station": station, "release": assignment["release"]}
            for (engine, config), configuration in self.configurations.items()
            for station, assignment in configuration["stations"].items()
            if assignment["variant_id"] == record["id"]
        ]
        return {"variant_id": record["id"], "uses": uses}

    def callout(self, query: str, figure: str, reference: int, numbering: str) -> dict:
        record = self.variant(query)
        catalog = record.get("catalog")
        if not catalog:
            raise ValueError(f"No structured catalog is indexed for {record['id']}")
        adapter = importlib.import_module(catalog["adapter"])
        return {
            "variant_id": record["id"],
            "catalog_source": catalog["source"],
            **adapter.lookup(figure, reference, numbering),
        }
