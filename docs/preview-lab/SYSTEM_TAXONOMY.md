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
  ID; additional Explorer memberships, never additional physical part boundaries.
- `installationGroup`: `installation_structure` for envelope hardware without
  a canonical primary system. May coexist with a primary for shared context;
  the primary wins for tree placement.
- `role`: one of `component`, `hardware`, `seal`, `blanking_cover`, or
  `cosmetic` for marked contracts. Helper-only meshes are not engineering parts.
- `teardownLayer`: non-negative ordinal integer; 0 (or the lowest present
  number) is outermost / removed first, and the highest number is the innermost
  fixed anchor. Values may be non-consecutive and are not time or distance.
  No layer is inferred by the reader.
- `variantNote` and `interfaceNote`: optional textual context.

Example proposed metadata for the carburetor (classification illustration, not
a new export or part-number claim):

```json
{
  "id": "example-carburetor",
  "primarySystem": "fuel_metering",
  "secondarySystems": ["induction"],
  "role": "component",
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

## Phase 2 — explicit exported part membership (#138)

The three animated-study producers enrich their JSON contract, not their geometry.
The additive top-level marker `systemTaxonomy: "medis.systems/v1"` means every
selectable part has either a canonical engineering primary system or an explicit
`installationGroup: "installation_structure"` (envelope-only parts). The latter
is deliberately not a fifteenth engineering system. `secondarySystems` is always
an array; shared membership requires an `interfaceNote`. Blanking covers include
a `variantNote`. Existing IDs, groups, motion definitions, schema and asset hash
are retained. The existing study flow `systems` array is **not** the taxonomy.

`core/system_membership.py` maps named assembly families and specific interfaces;
unknown families fail the bake rather than landing in a catch-all. Roles are
label-based engineering metadata, not a source-fidelity or airworthiness claim.
The standalone and shared motion bakers normalize their solver tiers at export:
raw tier 1 becomes contract layer 0, tier 2 becomes layer 1, and so on;
raw tier 0 (fixed anchor) becomes `max_tier + 1` where `max_tier` is the
maximum raw solver tier for that bake. The deliberate gap before the anchor is
valid: layers are ordinal; the solver's motion schedule is unchanged.
The installed story uses its eight removal groups (0 = cowling, 7 = propeller
and starter-ring removal), with the stationary crankshaft assembly at layer 8
within the unchanged legacy `crankshaft_propeller` group. Group-based inventory
estimates without solver tiers also place the anchor last; they are not timed
teardown measurements. The verifier enforces the five allowed role strings
above for marked contracts and leaves legacy contracts without a marker valid.

### Evidence and exceptions

- LW-10828 sump: lubrication, induction, power section; oil cooler and RH aft
  baffle: cooling and lubrication; 72566 ring: starting, electrical and power.
- The issue describes No. 3 shroud as sharing cabin heat. However,
  `c172p_heat_shroud.py` and `c172p_exhaust.py` explicitly identify 0554006-1 as
  carburetor heat; 0554001-9 is the separate cabin-heat shroud. The component
  memberships reflect those two actual modeled paths, not a fictitious connection.
- Cylinder heads/barrels retain power section with cooling and valve mechanism
  secondary; the individual valves, tappets and rocker gear belong to valve
  mechanism. Hardware and seals retain their parent system.
- Envelope-only cowling, mounts and livery have an installation grouping with no
  engineering primary, per Phase 1's approved design.

### Audit baseline (2026-12-16)

`scripts/fixtures/canonical_system_inventory.json` is a metadata-only snapshot of
IDs and legacy groups, with no geometry or protected reference documents. It
tests 2,060 occurrences across these actual input inventories:

| Contract | Selectable occurrences | Identity |
|---|---:|---|
| O-320-D2J | 615 | Published Preview Lab revision `a46bfac641414e0465f5f50ffc5b596323800601`; contract SHA-256 `0cbcdc148c6a248cf9a3e98b2b928570abf085672e4815475b76509df0aff301` |
| C172P serial 17274010 | 1,071 | Same revision; contract SHA-256 `c7430b4650c8ba1edb3b70458eab275d20f23693277a330a9bdef391f3680f13` |
| IO-320-B1A | 374 | 4212 `web/lycoming-io320-b1a-contract.json`, revision `99d92c3e39246411cded7acbbde03eecafdf6f9e`, Git blob `509fc1dda95425fa328e5935c4961e1267c065d1` |

All 2,060 classify and validate. This is an inventory audit, not a full native CAD
rebuild or promotion of the published assets. The current IO-320 Preview Lab
entry does not register a study contract; its latest preview correspondence has
not been verified against the teaching-site contract. Re-bake and check actual
GLB/contract pairs before publication. The historical contracts are not edited.

Reproduce with `python -m unittest scripts.test_system_membership`; to audit a
downloaded contract's metadata, run `python -m core.system_membership path/to/contract.json`.


## Phase 3 — Systems and Teardown Explorer (#139)

The Systems tab projects the four canonical tiers, including the separate
installation grouping, over the same engineering part boundaries. Primary and
secondary matches are opaque; surrounding context is ghosted at opacity 0.16.
Inspecting a secondary match reveals its Shared Interface badge and note.
The Teardown tab lists only published layer numbers, ascending: selecting layer
N peels all parts with an earlier layer, leaving N and the inner layers visible.
Clearing the focus restores the ordinary view without changing visibility
history. Unmapped parts remain unpeeled; no classifications or layers are
invented for legacy assets. The Parts tab keeps the original hierarchy browser.

The panel offers only the tabs a model has metadata for, and no tab switch when
that is Parts alone. The Hardware switch (Show hardware in the View sheet), shown
where a model records hardware or seal roles, filters only those, in all modes.
Manual hide/isolate still takes precedence; clearing the Explorer focus does
not undo manual visibility changes. Explorer filters are session-only, not
additions to the shared scene URL schema. Published GLB/contract pairs must be
rebaked with Phase 2 metadata to enable the new modes on legacy releases.
