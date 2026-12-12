# Cessna 172P lower-cowl induction filter

## Implemented revision, 12 December 2026

[Geometry d0383f9](https://github.com/Gideonamani/medis/commit/d0383f9bb94716a3975d852941d7c4673ea2064c) · [CAD, visual comparison and reports](https://drive.google.com/drive/folders/17WfShga7e2iv-xilKEEAnbeZ5oIQo2P1)

Gideonamani/medis, 172P 17274010, O-320-D2J, closed cowl, installed datums, no trial overrides. This update supersedes the Route E trial below for the branch model. Geometry remains provisional.

The 12 mm outward shift uses the revised chin normal in c172p_housing_datums.filter_pose. After the original 1 mm inset the element plane stands 11 mm proud. Its origin is (37.045, 0, −341.666) mm at 37.300° about Y. The contoured surround meets the adapter pan. The 1.5 mm seal touches the cover and the seat. These are intentional contacts. The offset, surround, screw engagement and seal are illustrative. Compression, retention and sealing performance remain unverified.

Installed and withdrawn endpoints against shell, baffles, airbox and ducting passed 39 and 18 screened pair checks. Internal checks passed 24 and 13. No continuous withdrawal sweep. The smallest selected gap is clamp to pan at 1.692 mm. See dossier 10 for tolerances and other gaps.

## Combined validation, 12 December 2026

[Combined report and experiment](https://drive.google.com/drive/folders/13O3IrPDa-CRATLWlG_VWcItDrzPsg890) · [Route E and measured distances](10_c172p_plumbing_ducting_exhaust.md)

On 79ca5e1 the illustrative 12 mm normal offset moved the filter 9.370 mm forward and 7.497 mm down. The cold hose was rebuilt from the shifted outlet to the original airbox. Exact checks against the cowl, baffles, airbox and duct group found zero hits in 15 screened installed pairs and 11 withdrawn pairs (75 mm element and 130 mm cover travel). The two poses were checked separately. These supplemental counts overlap the main audit. The cutout is unchanged, so the filter needs a supporting surround, seal and fastener design. Continuous removal and retention remain unresolved.

## 2026-12-12 review of 79ca5e1

[Visual comparison](https://drive.google.com/file/d/1hA8Avb3aZ_1yTX21NxfK5g3LZGUyCv8e/view) · [QA and experiment files](https://drive.google.com/drive/folders/1CnuFz8Mjn7gL_gQztRQpxtlQJ5lS4Zgf)

The reconstructed filter face already follows the local tangent at Z −335 mm with 1 mm inset. Forward-only shifts of 10 and 20 mm cleared pairs 2 and 4 but left 104.87 and 84.56 mm³ in pair 3. Moving the filter and hose start 12 mm outward along the normal (+9.37 X, −7.50 Z) left measured static gaps of 1.37, 2.03 and 7.70 mm for pairs 2–4. No shifted filter collision against the cowl or baffles was detected. The seated interface is unresolved. A new surround, fasteners, seal, retention and withdrawal checks are needed. The offset is illustrative, not a documented dimension.

Cessna P696-12 Fig. 68C identifies the stock C294510-0301 element and
four S1853-1 fasteners. Usable-on code B covers serial 17274010 and
calls out adapter pan 0552163-14 with cover 0552163-9. The figure
connects this pan to the forward airbox collar with hose S2282-2.
The POH equipment list confirms the filter number. [Cessna Fig. 68C](https://mxdocs.thrustinstitute.com/wp-content/uploads/2025/06/Cessna-172-1975-1986-compressed-1.pdf#page=407) ·
[172P POH equipment list](https://www.cpaviation.com/images/downloads/Cessna%20172P.pdf#page=118)

The figure sets the filter face and the cover opening as the registration
landmarks. The McFarlane cross-reference for Tempest AA10-7172 shows
a rectangular face, inclined edges and four retained fasteners.
Brackett publishes a compatible BA-5110A envelope of 6.5 by 6 by 1 in.
Use the 165.10 by 152.40 by 25.40 mm comparator for the unmeasured
OEM envelope. Use a pleated-media representation for the stock study.
The taper, corner radii, stud station and face angle are
reconstructions. The adapter pan has a rectangular mouth and a
round outlet, inferred from the IPC and hose mate. [Tempest filter and applicability](https://www.mcfarlaneaviation.com/products/AA10-7172/) ·
[Brackett BA-5110A comparator](https://www.brackettaerofilters.com/models/BA-5110A.html)

P696-12 lists four AN509-10R8 screws for the early code-B cover.
D2065-3-13 §11-46 describes a quick-release trim change with a broader
serial threshold. The study uses the code-B cover screw layout and
the four specified filter fasteners. The fitted retainer and the cowl
contour need review on the aircraft. [Cessna service manual, p. 11-21](https://intaerotechamt.com/Cessna/C172_7786_SM.pdf#page=291)

The local origin is the filter face center. +X is forward in the
installation and along the draft withdrawal path. The bench service
pose removes the cover and filter in sequence. The installed screen
compares the element footprint and outlet face against the existing
study's cowl and airbox datums.
