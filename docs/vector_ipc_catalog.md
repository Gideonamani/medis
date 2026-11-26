# Online Vector-Illustrated Parts Catalog (IPC) Directory

Curated directory of freely available **CAD-derived vector ATA-100 Illustrated Parts Catalogs** for scaling this repository to additional reciprocating aircraft engine families.

## Lycoming Engines (ATA-100 Vector Format)

| Family | Publication ID | Models Covered | Notes / Reuse Potential |
| :--- | :--- | :--- | :--- |
| **235 Series** | `PC-302-L2A-L2C` | O-235-L2A, -L2C | Compact 4-cyl sharing Lycoming split-crankcase & accessory architecture |
| **320 Series** | `PC-O-320-B1A` | O-320-B1A *(May 2016, 71 pp, 24 vector figs)* | Primary vector geometric basis for IO-320-B1A power core, cylinders, accessory housing, mags, starter |
| **320 Series** | `PC-203-1` | O-320-A2B, -A3B | Narrow-deck / early 320 reference |
| **320 Series** | `PC-203-3` to `PC-203-7` | O-320-E1A/-E2A/-E1F/-E2F/-E2B/-E2C/-E2D/-E3D/-E2G | Popular trainer variants (Cessna 172 / Piper Cherokee) |
| **320 Series** | `PC-O-320-D2J`, `PC-O-320-D3G` | O-320-D2J, O-320-D3G | 160 hp wide-deck trainer variants |
| **320 Series** | `PC-122-H` | O-320-H2AD (76 Series) | Single-drive dual-magneto, removable hydraulic tappet architecture |
| **360 Series** | `PC-IO-360-L2A` | IO-360-L2A *(Aug 2025)* | Parallel-valve fuel-injected 160/180 hp (Cessna 172R/S); shares 5.125" bore with IO-320 |
| **360 Series** | `PC-306-16` | IO-360-M1B | Forward horizontal fuel-injected 180 hp (Van's RV series) |
| **360 Series** | `PC-AEIO-360-B1F` | AEIO-360-B1F *(Jun 2025)* | Aerobatic inverted-oil fuel-injected variant |
| **360 Series** | `PC-306-4`, `-5`, `-6` | O-360-C1G, (L)O-360-A1H6, O-360-A1P | Carbureted 180 hp 4-cyl family |
| **540 Series** | `PC-IO-540-AE1A5`, `PC-IO-540-AB1A5`, `PC-615-IO-540-K1A5`, `PC-515-A4E5` | 6-cylinder 540 family *(2025 vector editions)* | Direct 6-cylinder extension of the 360 cylinder/valvetrain & shared `accessories/` modules |

## Other Manufacturers

| Manufacturer | Engine Family | Publication / Source | Notes |
| :--- | :--- | :--- | :--- |
| **BRP-Rotax** | 912 / 914 / 912 iS | Rotax Illustrated Parts Catalogs (official support portal) | Clean metric CAD-vector exploded diagrams; gearbox, liquid-cooled heads, dry-sump |
| **Continental Aerospace** | CD-135 / CD-155, IO-360-ES, IO-550 | Modern Continental ATA-100 IPCs | Older O-200 (`Form X-300xx`) manuals are legacy scans; modern diesel & 360/550 IPCs use clean vector art |

## Governing Pair for Current Build (`Lycoming IO-320-B1A`)
- **Vector Geometric Basis**: `PC-O-320-B1A` (tagged `similar-engine` — 1:1 on crankcase core, cranktrain, cylinders, accessory drives, magnetos, starter).
- **IO-320-B1A Governing Configuration**: `PC-303` (99 pp, wide-flange IO/AIO/LIO-320 IPC) + `60297-31` Operator's Manual + `SSP-1776-5` Service Table of Limits (governs No. 2 dynafocal mount, low-profile horizontal rear-mount oil sump Fig 37/40, RSA-5AD1 fuel injection & top flow divider Fig 42, 8" dipstick `77526`).
