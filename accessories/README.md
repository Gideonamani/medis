# Shared Multi-Engine Vendor Accessories (`accessories/`)

Aircraft piston engine accessories are standardized across many engine families (e.g., Bendix `S4LN-20/21` magnetos, Precision Airmotive `RSA-5AD1` fuel servos, Prestolite 12V starters, Lycoming-mount alternators, AC mechanical fuel pumps).

Each accessory gets its own dedicated research dossier, real-hardware reference photo pack, parametric `build123d` module, and side-by-side IPC fidelity sheet in **Wave 3**:

- `accessories/bendix_rsa5_injector/` — Precision Airmotive / Bendix RSA-5AD1 fuel injector servo, flow divider (`75278`/`77548`), and nozzles (`74151`)
- `accessories/bendix_s4ln_magneto/` — Bendix `S4LN-21` (impulse) & `S4LN-20` magnetos, distributor blocks, and shielded harness fittings
- `accessories/prestolite_starter/` — Prestolite 12V direct-drive starter (`76211`)
- `accessories/lycoming_alternator/` — Belt-driven 12V alternator (`78312`) & pulley
- `accessories/ac_fuel_pump/` — Engine-driven mechanical diaphragm fuel pump
- `accessories/lycoming_oil_pump/` — Dual-spur engine oil pump rotor/housing set

## Standard Local Coordinate Contract
Every accessory module exposes its geometry with its **mounting flange mating face at `X = 0`**, drive shaft axis along `X`, and bolt-pattern center at `(0, 0, 0)` so any engine assembly can mount it cleanly via a single `Location` from `interfaces.py`.
