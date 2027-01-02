# Drive layout

The project's Google Drive root is [`Code Projects / MEDIS`](https://drive.google.com/drive/folders/1GrCqNphvxalx5ckXIOEJApEjdh9tuZ5_). Git holds code, records and the IDs below. Drive holds publications, photographs, CAD exports, renders and working files (AGENTS.md, principle 5). It was called `Lycoming TTC` until 2026-12-09; the folder ID did not change.

The rule for choosing a folder: **file by the source of the evidence and the scope of the model.**
- A standalone engine, built from the engine maker's publications, goes under `Engines/`.
- A firewall-forward installation, built from the airframe maker's publications for one aircraft serial, goes under `Powerplants/`.
- A single accessory or part variant goes under `Component_Library/`.
- A study that compares designs across engines (mount types, propeller attachments, pistons) goes under `Studies/<Topic>/`, matching `studies/<topic>/` in the repository.

### Which reference folder

Evidence goes in `Reference/`. What we make from it (renders, exports, comparisons) goes in the other folders. Inside `Reference/`, ask **what the fact depends on**, in this order:

| Ask | Folder | Example |
|---|---|---|
| 1. Does the maker of one accessory publish it? | `Accessory makers/` | Hartzell's propeller manual, a magneto parts list |
| 2. Does it carry an aircraft part number, or change with the airframe or its serial number? | `Airframe/<aircraft>/` | Piper's parts catalogue, the aircraft's type certificate, engine mount, cowling, exhaust, oil cooler brackets, a photo of the engine bay |
| 3. Is it true of the engine on any aircraft? | `Lycoming/`, or the engine maker's folder | Lycoming's parts catalogue, a bare crankcase, a cylinder hold-down plate, even when the photo came from a Comanche |

- **One home for each file.** If two folders could use it, file it once and let the other side's checklist or register entry point to it. A copy kept in the owner's wider manuals library is named under `also_at`.
- **Extracts sit beside the book they came from**, stay under 8 MB, and carry the document number and subject in the name: `PA24_752-464_Powerplant.pdf`.
- **New photographs go in one labelled file per subject**, with the source, the aircraft and the limits of each photo. The older `Research_Photos` folders stay as they are.
- What an installation needs, and which file answers it, is in its [groundwork checklist](installation-groundwork.md).

### Living documents

Each of the [four steps](ROADMAP.md#from-family-to-installation-four-steps) keeps one living Google Doc. It explains; the numbers a model is built from stay in GitHub.

| Living document | Folder |
|---|---|
| Family dossier, with its PDF snapshot | `Reference/<engine maker>/`, such as `Lycoming/` or `Continental/` |
| Engine model | `Engines/<Maker> <model>/` |
| Accessory | `Reference/Accessory makers/`, beside its PDF dossier |
| Powerplant installation | `Powerplants/<Airframe> <serial> – <engine model>/` |

Update the same Google Doc rather than making a second one. A new PDF snapshot carries its date in the file name, and gets its own entry in the register.

```text
MEDIS/                                           1GrCqNphvxalx5ckXIOEJApEjdh9tuZ5_
  Reference/                                            1o-Nyqmr86STIdSe8VASCbqCYnyPBfS1e  publications, each in references/register.json
    Lycoming/                                           1wf0V-j3AJZWpF-E-cLIup7WY99Ih8NkU  Lycoming catalogues, manuals, SIs, SLs; FAA TCDS
    Continental/                                        1e3ZJ9Il9w9V6Ohfn6TfWOxjym9-3eDGh  Continental manuals, IPCs, spec sheets, family dossiers; FAA TCDS
    Airframe/                                           1H2Yw7a82big-F2jOix4eLjSdsGg5DJeo
      Piper PA-30/                                      1KUQabRw_c0zAhmhNMfF6wZ3ojXNmE0q2
      Cessna 172P/                                      1ev3Eb63VmFelmnwxwQY9QOSkf2YdKrX7
      Piper PA-28-181/                                  1iJO7mjpNZJhK-9ZhXIBYZGUNvGk2LQG9
      Piper PA-24/                                      1zt_kU5nACYHlIu61Ej4f9VYU05c2ueAw
        Archive - cross-filed manual copies/            1uGZbTYYL4fVkovRdkaje-fScskBTzdTA
        PA-24-250 - Later aircraft photo references/    19r_NyZDB0IxzHCW0Vm4tc66wBUtAIdiW
    Accessory makers/                                   1f7fvz0PmyntA7WGQmNLb6GNi7tTOrUqc  Precision Airmotive, Slick, Bendix, Parker LORD …
      Starting system/                                  1AT9dNSpxVaqJtpN6IBtL3oQsQKHyf7jZ  starters and ring gear drives
      Charging system/                                  1luATerngFb8f2XkP2xofSU34AVcVZ6x8  alternators, generators, belts and regulators
      Propeller and governor/                           1VYVrMkYoPnu4imKzXaSZZkNsqtTNW83-
      Ignition system/                                  1dCH8BVOVqryPTJvL5fTP0qVzs8ALz6CP  magnetos and harnesses
      Engine mounts/                                    112uafpaH8q0_RAqpvAXvADTJ6WgXrfpZ  LORD and Barry shock mount charts
      Fuel metering/                                    1cNVg6G_ux2OY-PqKWe_r6wGharKuYObX
        Marvel-Schebler/                                1rcz9Sytx6YiFEWOFpWsQflTH_AesFJ_P  float carburetors
    Handbooks/                                          1nTiVG4JJLKzHGnI7z66K6FJzlKrsgvci  FAA handbooks and other general texts
  Engines/                                              1RH9sNamcNvHFQJoTixBCJqHEOq0KIrlz
    Continental IO-520-F/                               1q2XHYIWdfoBRl2ENBhyzZiWW3dEo-UZX
      Research_Photos/                                  1UyCjCvR40KqrS9BOjjUWV_ExfZrVHCfD
      Exports_STEP/                                     123AkD5Z-h8aAnHwNmCqEmxLGyBB6EKUK
      Exports_GLB/                                      1WrYhFPIV58u_bmY96_fJnFz9SHgXrja6
      QA_Renders/                                       1YAbiVoVbMzdgZ75b7m9gSmsyvYxYaDWH
    Lycoming IO-320-B1A/                                1K8xogSl_TKnyWAmK7f7vLVBAU8TNmAW0
      Research_Photos/                                  1qo2WFqJWoV001tGJScs9a5Dbj6PwiEpp
      Exports_STEP/                                     17qgqJ1WLlklR-o6nnXvKI41km5sXt-Iu
      Exports_GLB/                                      1kPrfVpJjItJTofWzhvHxo1MzVjZ9521D
      QA_Renders/                                       1BikfKISUPsglaBHKjtbr-bKxdBgyquq1
      Configurations/piper-pa30-9525/                   1IAxRBZYmwpzf7inyLetxuToeT3r9FZjz
    Lycoming O-320-D2J/                                 1tkX3lJHgQlR4xsLy-UzunJAV8iyLHZrh
      Research_Photos/                                  11Y-kSM5S1ThO8VPO1LojKB_hW7QBWAs1
      Exports_STEP/                                     1SOIu8oDWztehp719WvcIESSM4HEo9gi-
      Exports_GLB/                                      1PRxPR9aF99ogKnCZO-BZLgaZzTiKTekb
      QA_Renders/                                       14bOeAN1dLd6pKn4tRq4Sagod7RLHyIgq
    Lycoming O-320-H2AD/                                1AX7g-T1cDmBMWjxNlcOmEuMt9t6xHdAC
      Research_Photos/                                  1UwBemGu2ZAveO9obS7ypsCzovas9z2UM
      QA_Renders/                                       1Q08CBwxQihO7QSfcOdFBIdjlCRtTtX8b
  Powerplants/                                          1aqjxvCkp7Y16l8eKJkW6yxAt9l8aFvNe
    Cessna 172P 17274010 – O-320-D2J/                   16JmdRdfi32XXvtKXQFqid1z7kfqLH2vY
      Research_Photos/                                  1_aR8bH1PfG2LPpyHfrtoiH1U3REJDqBS
      Exports_STEP/                                     1rjHxcoaIHMhRQeA8RKGIJazRD--NTSDR
      Exports_GLB/                                      1JQtoQRKkkIENY0OjK_nWnJsJjxJRxkPm
      QA_Renders/                                       1vUayzQZDUNWMqFuKUyLWaXS5-YRIblvk
    Piper PA-24-250 24-3081 to 24-3321 – O-540-A1D5/     1zK0Q_HyGpLoxPIYc2sYeI8wOyO_8L0bd
    Piper PA-30 30-1231 left – IO-320-B1A/              1C4ZoGe05RkJV8rGeILHBH85l7XlvkDMX
      Research_Photos/                                  1gA1ok_onvAKwl75xDCPGi0tFKxOdlhCj
      Exports_STEP/                                     1YQ3UvKx8DJ1PMAVmp4CJJA3ujqsc_HkL
      Exports_GLB/                                      1NwhhuM3yG1AlclxZFQf1IE4aSGbDGUbg
      QA_Renders/                                       1_194VDlQw-VK0bEEv9UBHF5KJHu7MfiU
    Piper PA-28-181 28-8190001 – O-360-A4M/             19o-OfSACurP7nUnwLUwpTG-a-k9ZfqrH
      Research_Photos/                                  1Kbd8uNSy9XB0Tc6qC3mUsiivzFVfvugY
      Exports_STEP/                                     1YgwlrmDceJKDI6SsUd-thMXMxESJKhSg
      Exports_GLB/                                      1hrxY-FideHFqP1oYfXXNhko7LnUnl-8s
      QA_Renders/                                       1bZUzdmYIztQz72Hzcq6IlNIgQjFgMWVi
  Studies/                                              1wpP5ePv3bc_qgMdxt-Ef-1zazp4g_l-l  cross-engine design studies, one folder per topic
    Engine mounts/                                      1SgUziT-TIvpzh99JnM6ydxqVvLnC0_mD  studies/engine-mounts
      Research_Photos/                                  1P2t9_UWRZoREke23aT8hwem-TH86ZBrK
      Exports_STEP/                                     1_Q9L_7jUkRomqNLdTfJZdWFY9b2Qfd4y
      Exports_GLB/                                      1D5F5E6Wf8XVQpiJ20gv8fLTHORoBeQ5s
      QA_Renders/                                       1d3-Gy7Hce-2CnR13FXqPeKMW3-L3bm8O
  Component_Library/                                    (moved in from the old root, unchanged)
  Web_Releases/<release-id>/                            (moved in) only exports a release record points to
  Working/<YYYY-MM-DD> <Task>/Renders, Notes            1XoN9lCPnTomSp4gIGpqmUwysuAGFv7f7
  Legacy/                                               1WPnB5CQuXVGbgcd4ynHX95zjZBpGtKbu  items not yet re-filed
```

## Naming

- **Folder names** describe their contents. They never name the agent that made them, so no `_Codex` or `_Claude` suffixes.
- **Engine folders** are named `<Maker> <model>`. **Powerplant folders** are named `<Airframe> <serial> [position] – <engine model>`. In the repository the same powerplant is `powerplants/<airframe>_<serial>[_position]_<engine_id>`, and that is its ID in `references/register.json`.
- **Exports** are named `<model-id>_<kind>_<YYYYMMDD>.<ext>`. The model ID is the one used in the release plan, the viewer's `models.json` and the contract file name.

## Who can move what

The Drive connector agents use can only rename, move or trash folders and files it created itself. Everything above was created that way, so agents can keep it tidy. Folders made by hand, or by an earlier agent connection, have to be moved by the owner in the Drive web app. Moving a file keeps its ID and any sharing set on the file itself, so the manifests and the viewer's links keep working.

## Moving in from the old root

The old root, [`Aircraft Reciprocating Engine Manuals / Lycoming_IO-320`](https://drive.google.com/drive/folders/1-nGflY8Woiuu_9ULlKe3FAiv8_XYkyPy), is part of a wider manuals library. Its manuals stay there, and independent copies are in `Reference/` (see [the reference register](../references/README.md)). Its working folders move as follows. Once they have moved, the `subfolders` and `drive_root_folder_id` entries in each `drive_manifest.json` are updated to match.

| Old folder | New place |
| --- | --- |
| `Exports_STEP`, `Exports_GLB`, `QA_Renders`, `Research_Photos` (IO-320-B1A files) | `Engines/Lycoming IO-320-B1A/` |
| `Cylinder_Assembly`, `Cylinder_Assembly_Codex`, `Crankshaft_and_Camshaft`, `Oil_Sump_and_Accessory_Housing_Codex` | `Engines/Lycoming IO-320-B1A/` |
| `PA30_9525_Accessory_Fit_Codex` | `Engines/Lycoming IO-320-B1A/Configurations/piper-pa30-9525/` |
| `PA30_Parametric_Routing_and_Finish_Codex`, `PA30_Nacelle_Component_Studies_Codex` | `Powerplants/Piper PA-30 30-1231 left – IO-320-B1A/` |
| `PA30_and_C172P_Powerplant_Studies_Codex` | The [C172P induction draft archive](https://drive.google.com/drive/folders/1hMhUwhynSFF0FTLKJhQSzV0Incy3G75x) moved to its serial-specific powerplant folder. Move each `*_powerplant.glb` to its powerplant, `lycoming_o320_d2j_engine_study.glb` to `Engines/Lycoming O-320-D2J/Exports_GLB`, and the remaining items to `Legacy/`. |
| `Magneto_Bendix_S20`, `Magneto_Slick_4373` | `Component_Library/Magnetos/` |
| `Component_Library`, `Web_Releases` | Top level, unchanged |
| `Exports_GLB/Lycoming_320_Web_Exports` | `Web_Releases/` |
| `Animated GLB Archives` (dated folders) | `Working/` |

The 4212PistonEngine site's own `published-models` folder is not part of this project and stays where it is.
