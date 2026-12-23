# Plane-Power 10-1051 alternator

Early component prototype for a PA-30 Twin Comanche with Lycoming IO-320-B1A. Lycoming configuration 9525 lists provision for a generator. The Plane-Power application chart lists TAL12-70 as a conversion for the PA-30/IO-320-B1A. Drawing 14-3001, Rev. A, page 1 identifies two 10-1051 belt-driven alternators with 1/2-inch V-belt pulleys, separate 10-8099 mounting kits, and external R1224 regulators. The prototype covers one alternator. [Lycoming 9525](https://www.lycoming.com/engines/9525) · [Application chart](https://hartzellaviation.com/wp-content/uploads/Application-Information-%E2%80%B9-Plane-Power-%E2%80%94-WordPress-1.pdf?from=qaa) · [Drawing 14-3001](https://ep.turbifycdn.com/ty/cdn/stylespilotshop/TAL12-70.pdf)

## Evidence

- Photos of an identified 10-1051 show cast front and rear frames, large offset mounting lugs, ventilation slots, visible copper windings, a rear terminal area, and a single belt pulley. Use the gallery for topology and relative proportions. [10-1051 photos](https://www.ebay.com/itm/266115246235) · [Exact servicing part](https://www.mcfarlaneaviation.com/products/10-1051/)
- Plane-Power describes TAL12-70 as a 12/14 V, 70 A conversion. The distributor’s standalone 10-1051 table also lists 60 A, so retain the kit context and leave a universal standalone rating unresolved. [Conversion kit](https://www.mcfarlaneaviation.com/products/TAL12-70/) · [Standalone part table](https://www.mcfarlaneaviation.com/products/10-1051/)
- Related AL-series drawing 10-1001 informs the rear field-terminal, output stud, and brush-holder arrangement. The drawing refers to a different model. Use it only as supporting family context. [AL-series drawing 10-1001](https://media.mcfarlaneaviation.com/documents/documents/al12-70-installation-instructions.pdf)

## Prototype geometry

Local +Z follows the shaft from the rear cover toward the belt pulley. Origin is at the rear cover pocket datum. Dimensions below are rounded for the educational prototype.

| Feature | Prototype dimension | Evidence |
| --- | --- | --- |
| Belt size | 1/2 in nominal | Documented by 14-3001, p. 1. 12.7 mm nominal belt width does not specify groove geometry. |
| Front and rear cast frames | Ø125 case, about 85 mm between rear cover plane and front bearing boss | Reconstructed proportions from photos. Absolute scale unverified. |
| Pulley | Ø68 × 23, one V groove | Reconstructed outside envelope, illustrative groove profile. |
| Mounting lugs | Approx. 146 mm span between centers, Ø12 and Ø9 holes | Illustrative centers and bores. Photo supports offset lug arrangement only. |
| Stator and copper slots | Ø105 OD, Ø75 ID, 27 mm stack | Illustrative internal packaging, copper visible through case vents. |
| Rotor, bearings and field hardware | Ø69 claw envelope, Ø17 shaft, Ø20 slip rings | Illustrative architecture and dimensions for cutaway. |
| Terminals and rear cover | Rear cover slots, external field posts and side output stud | Reconstructed appearance and illustrative locations. |

The front and rear cooling fans, claw pole geometry, windings, slip rings, brush holder and rectifier are schematic solids. Pole/slot counts, winding data, airflow, electrical performance, belt alignment and engine mounting are deferred. The model covers the alternator proper. The belt, mounting kit and external regulator are separate hardware.

## Catalogue and standalone builds

Run `python -m components variant 10-1051` to retrieve the study as
`plane_power:10-1051`. Keep TAL12-70, 10-8099 and R1224 separate so a kit,
mount or regulator lookup cannot silently select the alternator. The record
makes no installation or release claim. The standalone Preview Lab card has
operating and exploded clips; a versioned release record remains open under #107.

Use separate output directories because the two studies write the same filenames.

```sh
python -m accessories.plane_power_10_1051.geometry shared/downloads/10-1051/prototype
python -m accessories.plane_power_10_1051.photo shared/downloads/10-1051/photo
```

## Rebuild

```sh
python -m engines.lycoming_io320_b1a.subassemblies.plane_power_10_1051 shared/downloads/10-1051
```

## Revision 02 mounting webs

The identified alternator's rear photo shows rounded bosses supported by webs that flare toward the cast housing. Revision 02 reconstructs that shape with a wider and deeper root and rounded loft sections that taper toward the boss. The external boss rims have 1.6 mm fillets. The loft dimensions and fillet radius are illustrative. Bolt-hole centers and nominal bore diameters follow the first prototype.

```sh
python -m engines.lycoming_io320_b1a.subassemblies.plane_power_10_1051 shared/downloads/10-1051/rev-02
```

## Revision 03 mounting webs and case closing fasteners

The annotated rear view shows a broader taper and two case closing fasteners, one at each inboard web root. The reconstructed web sections widen from 34/29/15 mm to 40/34/19 mm. Raised longitudinal bosses in both castings house two separate studs, each shown with a rear washer and hex nut. Boss, stud and hardware dimensions are illustrative estimates from the photo. The original mounting bore axes and nominal diameters carry forward.
