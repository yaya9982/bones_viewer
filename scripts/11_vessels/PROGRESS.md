# Blood vessels: progress log

Task from the user (2026-12-25): "build the blood vessel models".

## What was built
- `human_skeleton_vessels.blend` = the muscles file (`10_muscles/human_skeleton_muscles.blend`, unchanged) + collection
  `Vessels` > `Arteries` (603) / `Veins` (371). Each object has custom props `fj`, `label` (BodyParts3D/FMA name), `kind`.
  Materials `Artery`, `Vein`. 1.61M tris.
- Source: every element file under FMA50722/50720/50723 (vascular tree regions, artery, vein) in the BodyParts3D 4.0
  is-a zip (`8_skull/refs/a1/bp3d/isa_BP3D_4.0_obj_99.zip`), CC BY 4.0. Same scan as the bones, so trunk/head vessels need no move.
- Scripts (`scripts/`):
  - `build_vessels.py`: reads them, frame `(v-o)*sc` (build_torso.prepare), per-limb TPS field (mlib.tps_field) from
    per-bone rigid fits: right arm = arms_pose kabsch (as build_arms), left arm = mirrored right fit refined by ICP onto the
    built left bones; legs ICP from identity; hand/foot group ICP then per-bone refit. Each vessel file is assigned to its
    nearest limb (median distance), weight 1 within 60 mm of that limb's bones, fading to 0 at 120 mm (no move).
    All fits rms < 0.8 mm (logs/build_vessels.txt). 646 s.
  - Thickness to scale (2026-12-25, in build_vessels.py before the bone fix): `scripts/vessel_diameters.json` holds typical
    adult diameters for 66 named vessels (standard reference ranges, mid values; NOT fact-checked by the 3-agent process).
    Mean tube radius from area+volume (A = 2V/r + 2 pi r^2, smaller root); each file is offset along its normals by
    r(k-1), k = target / thickest same-name piece. Branches whose name contains a table name (or a _FAMILY alias, e.g.
    coronary and cerebral branches) take that factor (clipped 0.5-2.5): 146 direct + 168 inherited; the other 660 keep
    the scan's thickness. Result: 59/66 named vessels within 10% of target, median error 1.3% (SVC reads low: short
    blob, measurement only). Scan factors were mostly 0.7-1.5; splenic vein x3.0, SMV x2.2, anterior tibial artery x0.51.
  - `fix_inside.py`: vessels with >5% of vertices in bone are first moved whole (up to 4 mm; kept if it halves the inside
    count: 153 vessels, mostly brain surface arteries against the skull, basilar on the clivus), then mlib.push_out moves
    the rest to 0.3 mm outside (19.7k vertices). After it: 1 vessel >1% inside (abdominal aorta 1.6%).
- Web: bones_viewer_app/viewer `?view=vessels` (tools/blender/build_vessels.sh -> export_vessels.py + gltfpack + build_vessel_data.mjs).

## Limits (tell the user)
- Not rigged: vessels stay at rest pose when the arm/leg/head sliders move.
- No heart, lungs or organs, so the coronary vessels, pulmonary trees and organ branches float.
- Push-out still flattens parts of vessels that run through bone (transverse foramina, suprascapular notch, radial groove):
  the bone models have no canals.
- Artery/vein pairs that were thickened can overlap each other a little (no vessel-vessel check).
- Small branches are as BodyParts3D has them (one scan); some trees are incomplete (e.g. few facial/scalp vessels).
