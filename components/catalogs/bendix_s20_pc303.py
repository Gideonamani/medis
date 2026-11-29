"""Read the PC-303 usage-B crosswalk without importing the CAD kernel."""

from engines.lycoming_io320_b1a.subassemblies.bendix_s20_catalog import (
    CATALOG_ONLY,
    ITEMS,
    USAGE_A_ONLY,
)

FIGURE = "pc303-fig24"
# Repeated occurrences in the usage-B build. The two shim rows are selectable
# series and the CAD build represents one occurrence of each.
REPEATED = {4: 2, 5: 3, 9: 3, 20: 4, 23: 3, 28: 5, 31: 3, 41: 4, 47: 2, 58: 2}
UNNUMBERED_IN_FIGURE = {53}


def usage_b_count(table_ref: int) -> int:
    return 0 if table_ref in CATALOG_ONLY else REPEATED.get(table_ref, 1)


def figure_callout(table_ref: int) -> int | None:
    if table_ref in UNNUMBERED_IN_FIGURE:
        return None
    return ITEMS[table_ref].figure_reference or table_ref


def entry(table_ref: int) -> dict:
    item = ITEMS[table_ref]
    occurrences = [
        f"pc303_{table_ref:02d}_{item.name}_{index}"
        for index in range(1, usage_b_count(table_ref) + 1)
    ]
    return {
        "table_reference": table_ref,
        "figure_callout": figure_callout(table_ref),
        "part_number": item.part_number,
        "part_name": item.name,
        "usage": "A only" if table_ref in USAGE_A_ONLY else "B",
        "installed_occurrences": occurrences,
        "catalog_assembly": table_ref == 48,
        "selectable_series": table_ref in (7, 12),
    }


def lookup(figure: str, reference: int, numbering: str) -> dict:
    if figure != FIGURE:
        raise ValueError(f"Unknown figure {figure!r}. Available figure: {FIGURE}")
    if numbering == "table":
        table_ref = reference
        if table_ref not in ITEMS:
            raise ValueError(f"Unknown PC-303 table reference {reference}")
    else:
        matches = [ref for ref in ITEMS if figure_callout(ref) == reference]
        if len(matches) != 1:
            raise ValueError(f"Unknown or ambiguous Figure 24 callout {reference}")
        table_ref = matches[0]
    result = entry(table_ref)
    if table_ref == 48:
        result["contains"] = [entry(ref) for ref in (49, 50, 51)]
    return result
