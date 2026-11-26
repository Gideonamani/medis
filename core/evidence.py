"""Evidence-tagged engineering specification primitives.

Every dimension or engineering property in an engine's `spec.py` is recorded as a
`Claim` carrying its value (in mm for linear dimensions), original source units,
evidence status, and exact manual/drawing locator.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

IN = 25.4  # mm per inch


class EvidenceStatus(str, Enum):
    DOCUMENTED = "documented"
    DERIVED = "derived"
    MEASURED = "measured"
    RECONSTRUCTED = "reconstructed"
    ILLUSTRATIVE = "illustrative"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True)
class Claim:
    """Single evidence-tagged dimensional or engineering specification."""

    name: str
    value: float
    unit: str
    status: EvidenceStatus
    source: str
    source_value: str = ""
    notes: str = ""

    def __float__(self) -> float:
        return float(self.value)

    @property
    def mm(self) -> float:
        if self.unit == "mm":
            return float(self.value)
        if self.unit == "in":
            return float(self.value) * IN
        raise ValueError(f"Claim '{self.name}' has unit '{self.unit}', not a length.")


def in_claim(
    name: str,
    inches: float,
    status: EvidenceStatus,
    source: str,
    source_value: str = "",
    notes: str = "",
) -> Claim:
    """Construct a linear length claim stored in mm from an imperial manual dimension."""
    src_val = source_value or f"{inches:.4f} in"
    return Claim(
        name=name,
        value=round(inches * IN, 4),
        unit="mm",
        status=status,
        source=source,
        source_value=src_val,
        notes=notes,
    )


def mm_claim(
    name: str,
    mm: float,
    status: EvidenceStatus,
    source: str,
    source_value: str = "",
    notes: str = "",
) -> Claim:
    """Construct a linear length claim directly in mm."""
    return Claim(
        name=name,
        value=float(mm),
        unit="mm",
        status=status,
        source=source,
        source_value=source_value or f"{mm:.3f} mm",
        notes=notes,
    )


def scalar_claim(
    name: str,
    value: float,
    unit: str,
    status: EvidenceStatus,
    source: str,
    source_value: str = "",
    notes: str = "",
) -> Claim:
    """Construct a non-length engineering claim (degrees, counts, ratios, HP, RPM)."""
    return Claim(
        name=name,
        value=float(value),
        unit=unit,
        status=status,
        source=source,
        source_value=source_value or f"{value} {unit}".strip(),
        notes=notes,
    )


def summarize_claims(claims: dict[str, Claim]) -> str:
    """Render a Markdown evidence table from a dict of Claim objects."""
    lines = [
        "| Parameter | Adopted Value | Unit | Source Value | Status | Source | Notes |",
        "| --- | ---: | --- | --- | --- | --- | --- |",
    ]
    for key, c in claims.items():
        lines.append(
            f"| `{key}` | {c.value:.3f} | {c.unit} | {c.source_value} | "
            f"`{c.status.value}` | {c.source} | {c.notes} |"
        )
    return "\n".join(lines)
