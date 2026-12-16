# Canonical engineering system metadata (Phase 1)

Owner decision for [#137](https://github.com/Gideonamani/medis/issues/137):
14 engineering systems, plus a separate installation structure grouping in
the fourth UI tier. The taxonomy aligns MEDIS teaching topics with FAA
handbooks; it is not an FAA-prescribed count of systems.

The Python source of truth is `core/systems.py`. Run
`python -m core.systems` to regenerate the viewer's typed mirror.
The Python unit tests prevent the two copies from drifting.

| Tier | Engineering IDs |
| --- | --- |
| Core & Propulsion | power_section, valve_mechanism, propeller |
| Air, Fuel & Thermal | induction, fuel_metering, exhaust, lubrication, cooling |
| Electrical, Control & Safety | ignition, starting, electrical, controls_indicating, environmental_pneumatic, fire_protection |
| Airframe Envelope | none; the separate installation_structure grouping lives here |

## Additive reader contract

Existing `id`, `label`, `group`, and `description` remain supported.
New optional fields are:

- `primarySystem`: one canonical system ID. It determines the existing tree
  placement when provided. Legacy inference remains when it is absent or invalid.
- `secondarySystems`: unique additional canonical IDs, excluding the primary
  ID; metadata only for now, never additional physical part boundaries.
- `installationGroup`: `installation_structure` for envelope hardware without
  a canonical primary system. May coexist with a primary for shared context;
  the primary wins for tree placement.
- `role`: semantic string (e.g. functional, hardware, seal, blanking_cover,
  cosmetic, helper). Helper-only meshes are not engineering parts.
- `teardownLayer`: non-negative integer, ordered from outside inward by later
  model assignments. No layer is inferred by the reader.
- `variantNote` and `interfaceNote`: optional textual context.

Example proposed metadata for the carburetor (classification illustration, not
a new export or part-number claim):

```json
{
  "id": "example-carburetor",
  "primarySystem": "fuel_metering",
  "secondarySystems": ["induction"],
  "role": "functional",
  "interfaceNote": "Meters fuel into the induction airflow."
}
```

Example installation-only grouping:

```json
{
  "id": "example-cowl",
  "installationGroup": "installation_structure"
}
```

Cutaway section meshes are attached to their physical host, regardless of
traversal order; orphan section faces are not counted as independent parts.
The viewer tolerates malformed optional metadata and uses legacy groups;
Python producers can use `validate_membership` to reject invalid assignments.

Phase 1 changes the reader only: existing serialized contracts and geometry
are unchanged. [#138](https://github.com/Gideonamani/medis/issues/138) will
populate and validate real contracts. [#139](https://github.com/Gideonamani/medis/issues/139)
will introduce multi-membership selection and tier/teardown controls. Update
the corresponding 4212PistonEngine contract consumer alongside the producer
change in Phase 2; no external contract is emitted here.

## Design reflection

A physical part can serve more than one system; represent that as membership
metadata rather than duplicated geometry or duplicated part counts. Keep the
installation structure visible to learners without pretending it is another
engine system. Legacy classification is retained as fallback, not asserted as
evidence of canonical functional membership.

References: FAA-H-8083-32B and FAA-H-8083-31B chapter locators are recorded
directly in the registry, with official URLs. The two airframe-related topic
groups use the Airframe Handbook's instruments and cabin environmental
control topics where appropriate.
