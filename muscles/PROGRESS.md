# Muscles: progress log (resume from here after a context reset)

Task from the user (2026-12-04): research and build muscle models. Order: arms first, then legs, then the rest of the
body. They must sit on and wrap the existing bones like real muscles. Work autonomously and make every decision; if
the session runs out of context, carry on.

Base file (read-only): `../testing_25_11_2026_9_full/human_skeleton_full.blend`. Output goes in this folder under new
file names.

Data: the BodyParts3D 4.0 is-a set holds about 433 muscle element files, in the same native frame as the bones.
- Zip: `../testing_25_11_2026_8_skull/refs/a1/bp3d/isa_BP3D_4.0_obj_99.zip`
- Map: `isa_element_parts.txt`; an `FJxxxxM` file is the mirrored (left) copy.

## Log
- 2026-12-04: created the folder; launched research agents a1-a3 (reports go to `research/aN.md`).

## Plan (provisional until research is in)
1. Arms: research -> build (register muscles to re-posed bones, push out of bone, skin to ArmRig) -> tests -> fact-check x3 -> fix.
2. Legs: same.
3. Trunk, neck, head: same.
Output file: `human_skeleton_muscles.blend` (new name), saved after every stage.
- a2 done: is-a set CC BY, blended-rigid registration <0.6 mm, SDF subtract bone, LBS/DQS+Shrinkwrap OUTSIDE; see research/a2.md
- a1 done: TPS registration (strain p95 .079) vs blended rigid (.09-.15); SDF-subtract bones+0.5mm, openvdb 0.5mm; Static bone needed (weight normalisation); LBS+Shrinkwrap OUTSIDE 0 pen; hand thumb mismatch; legs need per-bone ICP (muscle sides vs bone sides); --factory-startup; see research/a1.md
- a3 done. Synthesis + decisions: research/SYNTHESIS.md (TPS registration, SDF subtract bones+0.5 mm, bisector split of muscle pairs,
  decimate to max(2x src,1500), Static bone in ArmRig, Armature(ArmRig)+Armature(HandRig, Wrist remainder)+Shrinkwrap OUTSIDE vs proxy bones, left = scale -1 mirror sharing mesh).
- Wrote scripts/mlib.py (shared lib), scripts/build_arms.py (58 right-arm + girdle muscles, mirrored left), scripts/test_arms.py (attachments, mirror, overlap, 24 slider poses).
- 2026-12-04: build_arms.py launched (first run failed only because logs/ was missing). Output -> human_skeleton_muscles.blend, logs/build_arms*.txt/json.

## RESUME HERE
1. Check logs/build_arms_stdout.txt: it should end with "saved (rigged)". If not, fix the error and rerun:
   cd scripts && D:/blender.exe -b --factory-startup ../../testing_25_11_2026_9_full/human_skeleton_full.blend --python build_arms.py
2. Run the test: D:/blender.exe -b --factory-startup ../human_skeleton_muscles.blend --python test_arms.py -- dqs
   Rebuild with `-- --lbs` and test with tag lbs; keep the better one (penetration, then volume 0.8-1.25).
   Also run 9_full/scripts/test_full.py on the new file to confirm the rigs still pass.
3. Fact-check the arms with 3 agents, then fix. Then legs (LegRig + FootRig; legs need per-bone ICP, see a1), then trunk, neck and head.
- 2026-12-04: build_arms.py OK (443 s): 58 muscles/side, 357k tris (right), mirror check 1e-8, saved rigged human_skeleton_muscles.blend (DQS). PP1 refit rejected (30 deg; group fit kept) - check thumb muscles. Next: step 2 of RESUME HERE (tests).
- First arm test (old build) found:
  - 12 of 102 hand insertions >3 mm: FDP had no vertex within 60 mm of DP3. Suspected cause: the 2 % keep-shell rule dropped the tendon pieces; changed to an absolute 2 mm³ cutoff.
  - Left bone-penetration numbers were wrong: mirrored bones' normals point inward. Bone queries now run in each bone's own (unmirrored) frame.
  - Left pectoralis went 19 mm into the sternum (the midline bones are not symmetric). Each side is now rebuilt against its own bones (`mlib.build_side`); the left meshes are no longer shared mirror copies.
  - The test was slow: it rebuilt every bone's BVH per pose. It now builds them once and calls update() per pose.
- Arms rebuilt with these fixes (2026-12-04); leg build/test scripts written (build_legs.py, test_legs.py).
- My own inventory of the zip (`research/muscle_fj_all.tsv`, 272 non-M muscle files):
  - It confirms the agents' list of missing muscles.
  - The agents' inventories missed trapezius FJ1520/FJ1521, which do exist.
  - Head and neck muscles have real donor-left files (non-M), and those are used for the left side.
- New scripts: `build_trunk.py` and `test_trunk.py`, rigged to SkullRig.
  - New muscles give way to earlier-stage muscles (soft subtract, 0.2 mm).
  - Larynx, pharynx, tongue and palate muscles are left out.
- Bug found and fixed: `build_side` looked up left bones under their right names (`near` was empty). The arm build was restarted after the fix.
- Run order:
  1. `build_arms` (from the 9_full file)
  2. `test_arms`
  3. copy the file to `human_skeleton_muscles_stage1_arms.blend`
  4. `build_legs`
  5. `test_legs`
  6. copy to `_stage2_legs`
  7. `build_trunk`
  8. `test_trunk`
- Arm test v1, after the per-side rebuild:
  - up to 956 vertices inside bone, 8 mm deep;
  - volumes 0.06-5×;
  - 7 of 102 muscle ends more than 3 mm from their bone.
- `diag_deform.py`: shrinkwrap is not what changes volume; the skinning weights are.
- `diag_weights.py` compared weight variants. Laplacian-diffused weights (contact vertices within 1.5 mm pinned) + DQS was best: FCR 0.06 → 1.05 in pronation, supinator 0.2 → 1.4. Corrective Smooth added nothing.
- v2 (diffused + DQS, rest push-out, proxies at 20k faces, 0.25 mm margin on small bones):
  - at most 13 vertices inside bone at rest;
  - 456 at palm140 (brachioradialis and FCR going into the ULNA, which was not a shrinkwrap target);
  - FDP is still 13.5 mm short of DP3: its tendon end runs inside the other-scan finger bones and the bone cut deletes it.
- v3: shrinkwrap targets = long bones within 20 mm; `tendons_out()` moves tendon vertices that lie inside small bones onto their surface before the SDF. Rebuilding.
- v3: at most 45 vertices inside bone at any of 24 poses, max depth 1.15 mm, 0.9 s per slider change; FDP was still 13.9 mm short.
- v4 tie-break for coincident tendons: worse (56 overlapping pairs). Reverted.
- ROOT CAUSE of the FDP gap (`diag_fdp2-4.py`):
  - The base mesh reaches DP3 (0.3 mm); the evaluated mesh is 13 mm off.
  - The file was saved with hand curl 0.2 and the muscles were built in that pose, but the Armature modifier deforms relative to REST, so the curl was applied twice.
  - Fix: `mlib.rest_all()` zeroes all slider panels and pose bones before every build.
- v5 rebuild running.
- v5 (built at rest pose):
  - 3 of 102 ends > 3 mm, all thumb (APB 8.1, AddPoll 3.8, FPB 5.5: the Wikimedia hand's thumb vs BP3D; agent A1 saw the same).
  - Inside bone ≤ 24 vertices / 0.5 mm in arm poses. In the fist poses palmaris longus' aponeurosis went into the finger bones (92 vertices, 3.9 mm).
  - Volume range 0.29-2.37: brachialis 0.5 at elbow 142, triceps medial 2.4. This is the limit of skinning; disclose.
- v6: small-bone shrinkwrap reach 6 → 12 mm. Chain running: build_arms → test_arms v6 → copy to `human_skeleton_muscles_stage1_arms.blend` → build_legs → test_legs v1.
- Next: fact-check the arms ×3 on the stage1 file, renders (`scripts/render.py`), then fix the legs, then the trunk.

## 2026-12-04 later: arms v6 final, legs v1 -> v2
- Arms v6 (small-bone shrinkwrap reach 12 mm):
  - 3 of 102 attachment ends > 3 mm, all thumb (data mismatch);
  - at most 39/45 vertices inside bone (R/L), 1.13 mm deep;
  - left vs mirrored right: p95 0.65 mm;
  - 0.93 s per slider change;
  - saved as human_skeleton_muscles_stage1_arms.blend.
- Legs v1 (test_legs_v1):
  - attachments: 4 of 95 ends > 3 mm. Triceps surae is 53 mm off because the calcaneal tendon is a separate BP3D file (FJ1405, "tendon", not in the muscle list). The other three are EHL 7.8 mm, sartorius 4.7 mm and adductor hallucis 3.0 mm.
  - inside bone at most 13 vertices, 2.3 mm deep (plantaris at knee 135).
  - Two-joint muscles collapse: semitendinosus/biceps femoris 0.03 of volume in a squat, gastrocnemius 0.03 at hip 110 / knee 135.
- diag_legs.py: shrinkwrap and DQS are not the cause.
- diag_legs2.py: end pinning, confidence pinning and tau 15 were all erratic. The hamstrings barely touch bone mid-thigh, so diffusion blends them linearly between pelvis and tibia.
- Fix: scripts/add_stretch.py (post-process). One Stretch To bone per muscle (volume XZX) in MusRig_<region>:
  - ends are empties parented to the end bones' rig bones;
  - mixed in with an Armature modifier in multi-modifier mode, vertex group MusBlend (0 at bone contact and at the ends, 1 mid-belly);
  - kept per muscle only if the worst |log volume| over 9 poses drops by > 0.1 without adding inside-bone vertices.
- build_legs.py: added CalcanealTendon FJ1405 and IliotibialTract FJ1423. The test's TricepsSurae group includes the tendon.
- Run: cp stage1 -> main; build_legs; add_stretch legs; test_legs v2. human_skeleton_muscles_stage2_legs_prestretch.blend = the v1 legs.
- Fact-check of the arms: 3 agents (anatomy, deformation, pipeline/claims); reports go to factcheck/arms_a|b|c/REPORT.md.
- Fact-check reports are in factcheck/arms_a and arms_c (B is pending). Fixes applied on 2026-12-04:
  - mlib.thicken: thin parts (tendons) grow 0.35 mm before the SDF cut. Fixes the loose tendon pieces and the lost lumbrical tendons (C2, C3).
  - mlib.sync_lr: left muscles take the mirrored right weights (KDTree nearest vertex). Fixes the left arm deforming differently from the right (C1).
  - add_stretch decides keep/drop per L/R pair.
  - mlib.vox_vol: voxel volume in tests and in add_stretch (C4).
  - mlib.end_gaps: limb attachment tests are per end (A4).
  - TPS sparse prefix: "C" became C1-C7, because it also matched Clavicle (C6).
  - check_mlib.py: self-check (sphere voxel volume within 3%, slab thickening). Passed.
- Not fixable from this data, to disclose:
  - thumb short muscles miss PP1 by 2-7 mm;
  - subscapularis and supraspinatus are small;
  - rhomboids sit one vertebra high;
  - no extensor digitorum terminal slips;
  - FCR has no MC3 slip;
  - FJ1469 is the FPB deep head.
- Rebuild chain started (2026-12-04): build_arms, add_stretch arms, test_arms v7, then stage1_arms_v7.blend, build_legs, add_stretch legs, test_legs v2, then stage2_legs.blend. After that: build_trunk and test_trunk.
- Fact-check B (factcheck/arms_b/REPORT.md) led to two more fixes:
  - each Shrinkwrap is limited to vertices within reach+10 mm of its bone (vertex group SWv_<bone>). This fixes the 133 mm spike.
  - tendon weights are pinned within 4 mm of small bones. This fixes the finger tendons bowstringing in a fist.
- Disclosed, not fixed:
  - attachments slide 6-10 mm in extreme elbow/shoulder poses;
  - muscle-muscle penetration in poses (no muscle collision);
  - the scapula never moves (no shoulder rhythm in the skeleton rig).
- Chain restarted with all fixes (task b5fc24860).
- 2026-12-04 18:30 rebuild with all fixes:
  - sync_lr: 58 arm and 61 leg muscles.
  - add_stretch kept 30 of 80 arm and 36 of 102 leg candidates (voxel volume over 8-9 poses):
    - hamstrings worst |log V| 0.65 -> 0.17;
    - gastrocnemius medial 0.95 -> 0.14;
    - adductor longus 0.88 -> 0.07;
    - triceps medial 0.81 -> 0.30;
    - pronator quadratus 0.78 -> 0.19.
  - The tests crashed because the MusEnd empties had been linked into the muscle collections. Moved them to MusRigEnds (fix_ends.py on the file; add_stretch.py fixed).
- Running now: test_arms v7, test_legs v2, copy to stage2_legs, build_trunk, test_trunk v1.
- Test v7 (arms) / v2 (legs) after the rebuild:
  - Attachments: arms 3 of 102 (thumb only), legs 2 of 96 (EHL 7.5, sartorius 4.7). The triceps surae is now fixed by the calcaneal tendon.
  - Left vs right volume ratio 0.98-1.01.
  - Volume outside 0.8-1.25: arms 59 -> 39 muscles, legs 59 -> 40.
  - Bone penetration regressed (legs 1043 vertices / 14.8 mm at knee 135; brachioradialis 6.8 mm in pronation). Cause: the reach+10 mm shrinkwrap mask. Widened it to 60 mm (fix_swmask.py on the file, mlib for future builds).
- build_trunk crashed: FJ3152M is not in the zip. The left hip source is now the mirrored FJ3152.
- Running now: fix_swmask, test_arms v8, test_legs v3, stage2_legs copy, build_trunk, test_trunk v1.

## 2026-12-04 21:30 — mask fix results; trunk rebuild
- fix_swmask (60 mm masks, 1550 masks): arms v8 max depth 8.81 mm / 52 verts (was 9.7), legs v3 4.41 mm / 45 verts (was 14.8). Attach/volume unchanged (arms 3/102, legs 2/96; vol-outside 39/40).
- First trunk build was killed by Claude Code (system low on memory) after saving Trunk_R; restarted from _stage2_legs.blend (bkrm283jq: build_trunk -> test_trunk v1).
- Leg fact-check: 3 reworded agents running read-only (no Blender, to save memory).
- 22:02 trunk rebuild killed AGAIN by Claude Code low-memory guard, same place (Trunk_R saved, killed during L). Main file has arms+legs+Trunk_R.
- build_trunk.py split: `-- sdf` (pickle logs/trunk_sdf.pkl) then `-- rig R`, `-- rig L`, `-- rig Mid`, each its own process (rerun-safe).
- Leg fact-check done (factcheck/legs/REPORT.md); fixes applied to test_legs.py (per-side poses, hip_reached, strain_max, more ends) and add_stretch.py (parity inside, sync_lr after, unparented-end skip, toe/sub poses, rerun-safe).
- NEXT (needs user go after the memory kill): sdf -> rig R/L/Mid -> test_trunk v1 -> add_stretch legs -> test_legs v4 -> add_stretch arms -> test_arms v9.

## 2026-12-05 — trunk built; stretch rerun
- Trunk (split build, 4 processes): 133 muscles. test_trunk v1: attach 2/196 >3 mm (Omohyoid origin 5.2 mm both sides), max inside 801 verts / 5.09 mm, vol outside 0.8-1.25: geniohyoid, mylohyoid (0.29!), obliquus capitis inf, platysma. Copy: _stage3_trunk.blend.
- add_stretch rerun v1 (bug): kept legs 6/54, arms 12/52 because the "unparented end" skip also dropped muscles ending on STATIC bones (hip, scapula) -> hamstrings/adductors/RF not candidates. Fixed: skip only if no bone within 60 mm.
- test_legs v4 strain_max 7.2 came from sub-0.2 mm sliver edges; strain_max now ignores them. hipt33 R reaches only 0.5 (rig collision guard), hipa-20 L 0.3.
- arms v9 (12 stretch kept): inside 1.16 mm / 43 verts (better), vol-outside 55 (worse).
- Running b5on4n71u: add_stretch legs -> test_legs v5 -> add_stretch arms -> test_arms v10. Trunk fact-check: 3 agents running.
- Trunk fact-check done (factcheck/trunk/REPORT.md). Fixes in build_trunk.py (longus colli, FJ1581, FJ3288 left hip, -3 mm anchors, deny jaw/hyoid weights via mlib.make_and_rig(deny=)) and test_trunk.py (end_gaps, fuller EXP, missing/untested lists). NEXT after limb chain: build_trunk sdf + rig R/L/Mid, test_trunk v2.
- 2026-12-05 02:30 PC rebooted (Windows update) mid test_legs v5. add_stretch legs (fixed static-end rule) had finished: 102 candidates, kept 38, sync_lr done, saved.
- 14:08 restarted bq5sqb96q: test_legs v5 -> add_stretch arms -> test_arms v10 -> build_trunk sdf/rig R/L/Mid -> test_trunk v2 -> copy _stage3_trunk.
- Open: test_legs strain_max ~3.6 in hipf90 even ignoring <0.2 mm edges -> find which muscle/edges after v5.

## 2026-12-05 16:30 — v5/v10/v2 results, diagnostics, fixes
- Results: legs v5 attach 2/101, inside 42 verts / 4.07 mm, vol-outside 40, hip reached hipa-20 L 0.3, hipt33 R 0.5. Arms v10 (32 stretch kept) attach 3/102, depth 14.91 mm (!), vol-outside 43. Trunk v2: 135 muscles, nothing missing, attach 8/247, inside 1140 / 5.11 mm.
- Tests now record the deepest point (muscle > bone) and the max-strain muscle; env ONLY=pose1,pose2 runs a subset.
- Arms 14.9 mm = DeltoidSpinal_L into Humerus_L at fwd90: stretched verts were > 60 mm from the humerus at rest, so outside its SWv_ mask. add_stretch now adds every stretched vertex (MusBlend > 0) to all SWv_ masks (undone if dropped) and scores fwd=90 too.
- Trunk "Spinalis origin 99 mm" was a TEST error: BP3D FJ1543 ("spinalis", z 317-410 mm, T2..C3) is spinalis cervicis. EXP now (C6-T2 -> C2-C4).
- Trunk inside verts were the mandible swinging into neck muscles on jaw-open (omohyoid 375 etc.). fix_jaw.py: SW_Mandible (OUTSIDE, 0.5 mm, 60 mm mask) on the 14 muscles that hit it in jaw poses (platysma, SCM, omohyoid, mylohyoid, thyrohyoid, digastric, sternohyoid, stylohyoid).
- Leg strain_max 3.5-7.2 = edges COLLAPSING to ~0 length (shrinkwrap flattens two verts onto one bone point; plantaris 3.5 -> 0.0 mm on SW_Tibia), plus MusRig blend-boundary edges (quadratus femoris 0.6 -> 26 mm). Not thrown vertices. Limitation; p95 is 0.72.
- Knee 135: BF short head 26-30 verts into tibia/fibula (wedged between femur and tibia shrinkwraps), plantaris 8-12 verts judged inside patella. Limitation.
- Running bihy7l2m7: add_stretch arms, add_stretch legs, test_arms v11, test_legs v6, test_trunk v3, copy _stage4.

## 2026-12-05 evening — final state (stage4)
- add_stretch rerun with widened masks + fwd90: arms kept 32/80, legs 40/102.
- Arms v11: attach 3/102 (thumb: APB 6.5, FPB 4.9, AdP 3.2 mm), max depth 14.91 -> 1.16 mm, inside max 43 verts, vol-outside 43, strain p95 0.40.
- Legs v6: attach 2/101 (EHL 7.5, sartorius 4.7), depth 4.07 mm (BF short head in tib/fib at knee 135), vol-outside 38, strain p95 0.72; hip guard: hipa-20 L 0.3, hipt33 R 0.5.
- fix_jaw.py extended to lower teeth (hollow sockets in the mandible mesh): 23 jaw colliders. Trunk v4: 135 muscles, attach 6/247 (iliococcygeus 9.0/4.9 = arcus tendineus origin; mylohyoid 7.7/8.0 = raphe insertion; omohyoid 5.2 = sup. transverse ligament), max depth 5.11 -> 0.50 mm (offset level), vol-outside: mylohyoid 0.29, geniohyoid 0.65, platysma 0.67, obl. cap. inf. 0.74-1.22.
- render.py camera up-axis bug fixed (side views were rolled 90 deg). renders/final_{rest,flex}_*.png.
- Files: human_skeleton_muscles.blend (= _stage4.blend before teeth fix; main has teeth fix).

## 2026-12-06 — harder pose sets (MORE=1)
- Tests take MORE=1: arms 37 poses (20 extreme combos + 16 random seed 23), legs 35 (18 combos + 16 random seed 29), trunk 27 (3x3x3 jaw/nod/turn grid).
- more1 found: arms tw-60_el142_p140 forearm/hand into chest (pec into radius 7.1 mm, FDS in ribs 5-7, 580 verts); trunk jaw34+turn-38 SCM_R in mandible/teeth 2.2 mm (804 verts). Legs: nothing new (BFSH 5.1 mm at knee135_ank-40; hip guard hipa-20_hipt33 L 0.3, hipf110_hipt-33 0.9).
- Fixes: arm_controls_ui.py guard now needs 25 mm bone clearance forearm/hand vs chest (GAP; only that pose changes, shoulder 36->24 deg; 13 other poses still full). Copy in scripts/arm_controls_ui.py. fix_jaw.py samples the full jaw/nod/turn grid.
- more2: arms max depth 7.13 -> 2.88 mm (palmaris longus under PP3 when middle finger curls alone), inside 580 -> 89 verts; trunk 2.23 -> 0.50 mm, 804 -> 562 verts (surface contact at offset level).
- Known: arm slider update 3-8 s in -b (each guard step re-evaluates all muscles).
