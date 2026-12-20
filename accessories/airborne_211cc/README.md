# Airborne 211CC dry air pump and Lycoming 61098 adapter

From the repository root with the [CAD environment](../../docs/CONTRIBUTING.md) active, run
`python -m accessories.airborne_211cc.models` to request both standalone models.
For native geometry checks without the CAD server, run
`python -m unittest scripts.test_airborne_211cc`.

| Entry point | Included geometry | Local datum |
| --- | --- | --- |
| `airborne_211cc` | Finned body, end cover, coupling and two hose nipples | Pump flange at X = 0, coupling reaches into negative X |
| `lycoming_61098` | Drive adapter body | Housing face at X = 0, pump pad at positive X |

Each model starts at its own mounting face. For an installed stack use
[`build_installed_parts(housing_pad)`](geometry.py), which mates the ports and
adds both gaskets, studs and nuts. Superimposing the standalone origins would
put the adapter inside the pump.

The [specification](spec.py) records the C172P configuration, replacement-family
envelope evidence and reconstructed details. The inlet on local +Y connects to
the firewall vacuum filter. The outlet on −Y exhausts overboard. The tests
compare each labelled nipple to its hose endpoint so a reversal cannot pass
on overall dimensions alone.

[Issue #108](https://github.com/Gideonamani/medis/issues/108) remains open.
These are static exteriors. The rotor, vanes and driven gear still need
research and modelling before an operating demonstration. Static visual review,
motion validation, a versioned release and Preview Lab publication remain pending.
