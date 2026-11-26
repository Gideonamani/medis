---
name: engine-cad-module
description: Parametric build123d and text-to-cad modeling standard for scalable multi-engine aircraft CAD subassemblies. Enforces shared datums from interfaces.py, evidence-tagged dimensions from spec.py, realistic materials/finishes, cutaway support, and exploded-view metadata.
---

# Engine CAD Module Standard (`text-to-cad` + `build123d`)

Use this skill whenever writing or updating a parametric engine part, subassembly, or master assembly in `engines/<engine>/`.

## Coordinate & Unit Standard

- **Units**: Millimetres (`mm`) everywhere in `build123d` geometry. Convert imperial manual dimensions cleanly via `IN = 25.4` in `spec.py`.
- **World axes** (consistent across all engines):
  - `+X`: Forward (toward propeller flange)
  - `+Y`: Left / Port (pilot's left looking forward; Lycoming Cyls #2 & #4)
  - `-Y`: Right / Starboard (Lycoming Cyls #1 & #3)
  - `+Z`: Up (crankcase top / flow divider)
  - Origin `(0, 0, 0)`: Defined once in `engines/<engine>/interfaces.py` (crankshaft centerline at the forward face of the crankcase nose flange unless specified otherwise).

## `text-to-cad` (`cad`) Script Contract

1. **Attribute-style import**: Always use `import build123d as bd` (never top-level `from build123d import Box`) so the OCCT kernel stays lazy in `cad run`.
2. **Entrypoints & caching**:
   - Export zero-argument `@model` functions for every standalone subassembly or master assembly (e.g., `@model def crankcase(): ...`).
   - Use `@memo` on heavy reusable building blocks (e.g., finned cylinder head, gear teeth, repeating fasteners) shared across multiple models.
   - Guard direct invocations under `if __name__ == "__main__":` so master assemblies can import and call subassemblies cleanly.
3. **Zero magic numbers**:
   - Pull all dimensions from `engines/<engine>/spec.py` and all mating coordinates/planes/bolt circles from `engines/<engine>/interfaces.py`.
   - Reuse standard mechanical primitives from `core/primitives.py` (flanges, bolt circles, hex plugs, studs, beaded hose barbs, stiffening ribs, cooling fins).
4. **Labels, Materials & Visual Realism**:
   - Assign a unique, descriptive `.label` to every solid or sub-compound (e.g., `crankcase_left_half`, `crank_prop_flange_bushing_1`, `sump_intake_runner_cyl1`) so viewer selection, X-Ray isolation, and interference audits identify parts cleanly.
   - Assign realistic finishes from `core/materials.py` (e.g., Lycoming cast gray crankcase, alodine tan oil sump, dark nitrided cylinder barrels, brushed cast aluminum heads, machined steel crankshaft/rods, cadmium yellow oil cap/flow divider, brass fittings, matte black ignition harness/starter).
   - Model real casting details from the research dossier: fillets, chamfers, webs, stiffening ribs, bolt bosses, mating flanges, and recessed fasteners. Avoid primitive box/cylinder stand-ins.

## Cutaway, Exploded & Systems Metadata

- Every subassembly module should expose:
  - A pure builder function `build_<name>(...) -> bd.Compound` that can be composed into `complete`, `cutaway`, and `exploded` master assemblies.
  - `SYSTEM_TAG` (one of: `core_structure`, `cranktrain`, `cylinders_valvetrain`, `induction_fuel`, `lubrication`, `ignition_electrical`, `exhaust`) for the 6-system interactive review viewer.
  - `EXPLODE_VECTOR` (in mm, e.g., `(0, -90, 0)` for right-bank cylinders) for clean non-colliding exploded assembly generation.
- For cutaway builds, use `core/cutaway.py` so section-cut faces are painted cutaway red (`#c62828`) while original exterior surfaces retain their real finish.

## Running & Exporting

```bash
export PATH="$HOME/.local/bin:$PATH"
cad server start   # once per session if not already running
PYTHONPATH=. cad run engines/lycoming_io320_b1a/subassemblies/<module>.py
```
