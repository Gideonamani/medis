# O-320-D2J accessory port from former Issue 37

Scope covers the LW-18402-2 case sidewall filler and ALX-8403 installation, plus the serial 17274010 cooler circuit. The port starts at MEDIS main `a21d446`. [MEDIS PR #18](https://github.com/Gideonamani/medis/pull/18) is the baseline for the drainbacks, KA12, harness and incremental assembly audit.

## Source recovery

The former `codex/issue-7-d2j-closeout` branch and `8125e13` commit did not resolve locally or on GitHub. The archived MEDIS bundles list older main and CI refs. The fallback packages carry exchange geometry, render checkpoints, measurements and some routing utilities. They omit the original parametric case boss and alternator builders, the complete cooler generator and the oil-state baking source.

| Evidence | Modeling use |
| --- | --- |
| [Closeout CAD and checks](https://drive.google.com/file/d/1C2CPwE6UgzIM8t0i_9pC2r7Auq5QENwT/view), `case-guide-exit-r1.2.step`, `wall/filler-wall-checks.json` | Recover turned boss stations, counterbore and 1.2 mm guide runout. Reference the prior wall and mount-relief checks. |
| [Revised filler study](https://drive.google.com/file/d/1Kb4IIWR_aiqcZS1OLsCwH1CuAW487OIq/view), `d2j-revised-filler-installed.glb`, `d2j-revised-filler-checks.json` | Recover the 58°/58° orientation, short-tube geometry and full-size withdrawal allowance. Earlier orientation and long-tube tests remain archived. |
| [Refined routing and oil states](https://drive.google.com/file/d/1c2fSN2Yjcp8uKWVUUDExbwrboLcoHyg_/view), `alt-repro/alternator-bracket-fit.glb` | Recover bracket shoe and eye extents, the link pose, the trial hose controls and the intended hot and cold flow sequences. |
| [Aligned truss and service checks](https://drive.google.com/file/d/1eVuQ9K2mXdv2QHD8maTRi0jnca6O-QFl/view) | Reference the archived tool-radius screens, fan and pulley sampling and a separate trial truss aligned to case mount axes. |
| [D2J illustrated parts catalog](https://drive.google.com/file/d/1oXslHhjFBcGOwTXqe9-Nr77oHMJ-PpPQ/view), October 21, 2016, Figs. 1 and 13 | Alternate brace and attaching hardware identities, short gage tube and its seals. |
| [Cessna P696-12 Fig. 68C](https://drive.google.com/file/d/1VMoTPs4DL9d6W00ISb7lGvnSdFsvgAFA/view) | Cooler supply/return assignment, hose part numbers and early lower tee. |

The old filler was already visible in a C172P audit as an imported proxy, while the production engine still carried a rear-port placeholder. The new stack follows the engine datum shared with the starboard casting. The ALX-8403 rotating model, drive position and belt are inherited from main. The shoes, bridges and eyes are reconstructed from the trial GLB and seated on the current model. Actual bracket contours, slot travel, attaching stack effectivity and filler casting thickness require hardware dimensions.

## Review record

The [dated Drive gallery](https://drive.google.com/drive/folders/1sAkk9eFxaVVB0-MYXMY6EINkWZdcD2zv) holds this port's checkpoints. [Earlier iterations](https://drive.google.com/drive/folders/1Io-J6odWopKNO8HlQQDppC6z04az6jxw) remain in their source archive. [Archived CI results](https://drive.google.com/file/d/1WtHZ3SmzUTKpxY3PTVZYd1sdzQUDyBCd/view) record 18/18 on the former branch.
