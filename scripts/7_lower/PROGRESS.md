# Task (user, 2026-11-29)
"Make movement tests for foot, and fix the hand tests. And also add tests to arms. After that, start doing research and make the lower body bone structure asw. Automate this urself, so if u run outta tokens in a process, continue at the next reset. Finish all these tasks and make decisions all by urself"

Rules: work in BACKGROUND Blender (`D:/blender.exe -b file --python x.py`), user's live Blender has human_upper_body.blend open: do not touch it.
Save as you go. CLAUDE.md research rule: 3 parallel reworded research agents, then 3 fact-check agents. No email/personal info to outside services.
Back up any .blend before overwriting (human_hand_before_2026-11-29.blend done).

# Steps
- [ ] 1 hand: left sign bug, overlaps (30 pairs), MC1 stray shell, limits; tests pass on both hands
- [ ] 2 foot: rig + controls + movement tests, both feet
- [ ] 3 arms: rig (shoulder, elbow, forearm rotation) + movement tests
- [ ] 4 lower body (L1-L5, discs, sacrum, coccyx, hips, femur, patella, tibia, fibula): research x3 -> research/a1..a3.md
- [ ] 5 lower body build (torso pipeline), tests
- [ ] 6 fact-check x3 -> research/fc1..fc3.md, correct
- [ ] 7 memory + final report; CronDelete the resume job

# Log
- Sun, Nov 29, 2026 10:21:28 PM: launched 3 research agents (lower body); cron job 18732087 hourly
- hand: scripts/fix_hand.py -> human_hand_stage1.blend (rest overlaps 0). Next: pivots/slides/limits (scripts/rig_fix.py), shared tool testing_25_11_2026_7_lower/scripts/kin.py
- research a1 done. hand: rig_fix.py + test_hand.py; tuning sesamoid follow factor
- STEP 1 DONE: hands: human_hand.blend + human_hand_left.blend, 128 poses each 0 fails, mirror err 0.0 mm (backups *_before_2026-11-29.blend; renders fixed_*.png)
- Research a1,a2,a3 done. DECISIONS for build: BP3D4 OBJs (refs/a3), one scale 0.97834 in torso frame (v-o)*sc; foot rescaled x0.9620, ICP on talus;
  shift hips+legs x -0.65 native (spine mirror plane); mirror LEFT hip bone to right (right one penetrates sacrum); centre femoral head in socket
  (R -4.0,-2.3,0 / L +4.4,-2.4,0 native); tibia drop 1-2 mm; patella +10 z, 3 ant; FJ3211 = T12/L1 disc (build it);
  discs rebuilt cleanly; coccyx cut from sacrum native z~815; subdivide coarse meshes; genus asserts sacrum 8, hip 1, L 1.
  Keep+disclose: lordosis/PI, body width, mLDFA/MPTA, tibial slope.
- foot: rig_foot.py (kin2.py helper) -> human_foot_stage1.blend, then test_foot.py
- NOTE: long bash heredocs fail in this shell; use Write tool for scripts
- STEP 2 DONE: feet rigged (FootRig), test_foot.py 95 poses R and L 0 fails. Next STEP 3 arms (copy human_upper_body.blend, do NOT touch user's open Blender)
- STEP 3 DONE: arms rigged in testing_25_11_2026_6_arms/human_upper_body_rigged.blend (rig_arms.py, test_arms.py): 120 poses/side 0 fails, mirror 0. STEP 4 research DONE. NEXT: STEP 5 lower build (scripts/lower_load.py, build_lower.py; base file = human_upper_body_rigged.blend -> testing_25_11_2026_7_lower/human_skeleton.blend)
- build_lower.py started Sun, Nov 29, 2026 11:31:37 PM; log build_log.txt
- build_lower stage1 done; fixing discs as height-field (scripts/discs.py), then add feet + rigs
- discs.py, finish.py (--sac), recap.py run on stage1: all genus OK, no overlaps (Coccyx-Sacrum -5.9 is a false sign at the cut edge, z-ranges disjoint by 0.9 mm). Now rig_legs.py -> human_skeleton.blend
- rig_legs.py + leg_ui.py -> human_skeleton.blend; test_legs run; built_meshes_mm.npz exported; STEP 6 fact-check agents next
- STEP 5 DONE (test_legs 78 poses/side, 0 fails, mirror 0.001). STEP 6: 3 fact-check agents launched 00:3x; when done apply corrections, rerun test_legs/test_arms/check_lower on human_skeleton.blend, rerender, memory, final report, CronDelete 18732087
- fc3 done (research/fc3.md). Must: sacral canal tube, patella extra dz+6 dy-3 (scaled mm). Should: disc outline clip to endplates, L5/S1 disc, export_npz flip. Waiting fc1, fc2 before rebuilding.
- fc1 done (fc1.md). Must: npz flip, L5/S1 disc lip (interpolate outline between rims +0.8). Should: patella total +14..16/-6, symphysis disc cap 8/hull 8mm/inset 0, rerender knee/ankle aims, sacrococcygeal disc. Waiting fc2.
- fc2 done (fc2.md). fix1.py -> human_skeleton_stage2.blend made (sacral canal, patella +5/-3, discs re-outlined, pubic + sacrococcygeal discs). TODO list:
  [ ] check Disc_L5-L5 -1.58 (false sign?) and sacrum look
  [ ] foot: subtalar sign (limits -5..+10, invert=+? verify by MT5 vs MT1 heights), sesamoid follower 1.0 -> rebuild R/L, test
  [ ] arms: rotation order YZX on Shoulder; elbow zero-slide hinge (pivot -1.5,-3.5; tilt -9/-1), radius own shift; DRUJ axis (+-opening penalty; ulnar head centroid + (-1,+1.5)); UI give-way on collision
  [ ] hip YZX; knee 5-DOF with internal rotation + AP + both compartments, limit 140; hip ext 17; patella 6-DOF tracking both facets; ankle less lateral drift; smoother driver keys; UI give-way
  [ ] hand: PP1 z limit +-6, MC1 x -25
  [ ] tests: add facing-area congruence (>30% of rest), limit corners; export_npz flip faces when det<0; rerender; final
- [x] Disc_L5 false sign ok, sacrum ok. [x] feet redone R/L (contact check added) 0 fails. [x] hands limits redone R/L 0 fails. NEXT arms (rig_arms.py)
- arms: rig_arms.py rewritten (YZX, ulna hinge, radius shift, DRUJ axis), test_arms.py via sliders+contact area; running
- [x] ARMS DONE: 160 poses/side incl corners, 0 fails, contact>=70%. Now legs: rig_legs.py rewritten (knee 5-DOF, patella 6-DOF, YZX) run on human_skeleton_stage2.blend
- knee/patella solved OK; test_legs.py rewritten (sliders, contact, directions, corners); rerunning rig_legs then test
- legs R 130 poses 0 fails; L running; then arms test on human_skeleton, check_lower, export, memory, report
- ALL STEPS DONE Mon, Nov 30, 2026  4:48:08 AM
