# Human skeleton in Blender: project handoff

This is written for a Claude session that starts with no memory of the project. Read it fully before touching anything.
Last updated 2026-12-02. All paths are relative to `C:/Users/USER/Desktop/coding/claude_code_project/blender/` unless written in full.

---

## 1. What exists (one-paragraph summary)

There is a complete adult male human skeleton with **all 206 bones as separate Blender objects**, in one file:
**`testing_25_11_2026_9_full/human_skeleton_full.blend`** (≈393 MB, compressed). On top of the 206 bones it also contains
28 teeth, 24 intervertebral/other discs and cartilages, and sesamoids. Every joint group is rigged and has a
slider panel. Arms, legs, hands, feet, jaw and head move without bones passing through each other: about 1,400 test poses,
0 failures. Most bones are rebuilt from **BodyParts3D**, scan-derived surfaces of one adult male, so they are anatomically
realistic, not hand-sculpted. The ear ossicles come from the **OpenEar** CT dataset. The model went through two rounds of
3-agent research and 3-agent fact-checking. The known remaining flaws are listed in section 9.

---

## 2. Rules the user has set (follow them)

1. **Research rule (also in `../CLAUDE.md`):** when the user asks for research, run **3 subagents in parallel** per topic.
   - Give them the same task in noticeably different wording.
   - Ask each to tag claims VERIFIED (primary source read, with URL) or UNVERIFIED, and to flag conflicts.
   - When all 3 finish, compare them and settle disagreements yourself against primary sources and code or measurements.
   - When something is built from research, **fact-check it with 3 more parallel subagents**, then correct it.
   - **Tell the user which disagreements were found and how they were resolved.**
   - The phrase "same modeling procedure as always" means this whole loop: research ×3, then build, then test,
     then fact-check ×3, then correct.
2. **Save as you go.** Save the .blend after every rebuild or major edit.
3. **Every new piece of work goes in a new `blender/testing_25_11_2026_<n>_<name>/` folder** (the next one would be
   `..._10_...`). Keep `scripts/`, `renders/`, `research/` and `PROGRESS.md` inside it. The date in the folder name stayed
   `25_11_2026` for the whole project.
4. **Never touch the user's live Blender.** The user often has a file open in the Blender GUI, and the Blender MCP server
   drives that live session. Do all building headless with `D:/blender.exe -b <file> --python <script>` and save under
   **new file names**. The MCP connection is often disconnected anyway.
5. **Privacy:** never send the user's name, email or other personal details to websites or APIs.
6. **Autonomy:** the user often says "automate this yourself, make decisions yourself". When they do:
   - Keep going without asking.
   - Keep a `PROGRESS.md` log so work can resume after a context reset.
   - If asked, use a recurring CronCreate "resume" job and delete it when done.
7. **Report honestly.**
   - Give test results with numbers.
   - List what was not fixed.
   - Never claim "0 overlaps" from a weak test. Earlier min-distance tests passed dislocated joints.

---

## 3. Files: where everything is

| Folder | Main file(s) | What it is |
|---|---|---|
| `testing_25_11_2026_9_full/` | **`human_skeleton_full.blend`** | **FINAL. Everything in one file, all 206 bones.** |
| `testing_25_11_2026_8_skull/` | `human_skeleton.blend` (+ `_stage3`) | Body + new separate skull (no hands). Skull build pipeline. `CREDITS.txt` |
| `testing_25_11_2026_7_lower/` | `human_skeleton.blend` (+ stage1/2) | Torso + arms + lower body + feet, rigged (older, no skull/hands) |
| `testing_25_11_2026_6_arms/` | `human_upper_body_rigged.blend` | Torso + arms (rigged). `human_upper_body.blend` = the user's original, do not edit |
| `testing_25_11_2026_5_torso/` | `human_torso.blend` | Neck + thorax + shoulder girdle. **Holds the shared build library** |
| `testing_25_11_2026_4_foot/` | `human_foot.blend`, `human_foot_left.blend` | Standalone right/left foot with FootRig |
| `testing_25_11_2026_3_hand/` | `human_hand.blend`, `human_hand_left.blend` | Standalone right/left hand with HandRig (source of the attached hands) |
| `testing_25_11_2026_2/` | `human_skull.blend` | **Obsolete** first skull (procedural sculpt, one lump). Replaced by 8_skull |
| `testing_25_11_2026/` | `fender_style_deluxe_combo.blend` | Unrelated guitar-amp model |

Backups `*_before_2026-11-29.blend` exist in the hand and foot folders. Each folder's `PROGRESS.md`, `build_log.txt` and
`research/*.md` hold the detailed history.

**Notes in auto-memory** (`C:/Users/USER/.claude/projects/C--Users-USER-Desktop-coding-claude-code-project/memory/`):
- `blender-full-skeleton-one-file.md`
- `blender-full-skull-206.md`
- `blender-lower-body-model.md`
- `blender-torso-model.md`
- `blender-arms-model.md`
- `blender-hand-model.md`
- `blender-foot-model.md`

---

## 4. Contents of the final file (`human_skeleton_full.blend`)

### Bone count (206, counted from the file by `9_full/scripts/count_render.py`)

| Region | Bones | Object names |
|---|---|---|
| Skull | 22 | Frontal, Parietal_L/R, Occipital, Temporal_L/R, Sphenoid, Ethmoid (collection `Skull_Cranium`); Maxilla_L/R, Zygomatic_L/R, Nasal_L/R, Lacrimal_L/R, Palatine_L/R, InfConcha_L/R, Vomer (`Skull_Face`); Mandible (`Skull_Jaw`) |
| Ear ossicles | 6 | Malleus/Incus/Stapes_L/R (`Skull_Ossicles`) |
| Hyoid | 1 | Hyoid (`Skull_HyoidBone`) |
| Spine | 26 | C1-C7, T1-T12 (`Spine`), L1-L5, Sacrum, Coccyx (`LowerBody`) |
| Ribs | 24 | Rib1_L ... Rib12_R |
| Sternum | 1 (3 objects) | Manubrium, SternumBody, Xiphoid |
| Shoulder girdle | 4 | Clavicle_L/R, Scapula_L/R |
| Arms | 6 | Humerus/Radius/Ulna_L/R (`Arms`) |
| Hands | 54 | `Hand_<bone>_<side>`, e.g. Hand_Scaphoid_R, Hand_MC1_L, Hand_PP2_R (`Hand_R`, `Hand_L`) |
| Pelvis | 2 | HipBone_L/R |
| Legs | 8 | Femur, Patella, Tibia, Fibula _L/R |
| Feet | 52 | Talus_R, Calcaneus_R, Navicular_R, Cuboid_R, Med/Int/LatCuneiform_R, MT1-5_R, PP1-5_R, MP2-5_R, DP1-5_R (and _L) (`Foot_R`, `Foot_L`) |

**Extras (not counted in the 206):**
- 28 teeth, `Tooth_<FDI>` (11-17, 21-27, 31-37, 41-47). There are no third molars: the donor had none and had no room for them.
- Discs: `Disc_C2` ... `Disc_L5`, `Disc_SacroCoccygeal`, `PubicSymphysis`.
- Costal cartilages: `CC1-7_L/R`, `CC8_10_L/R`.
- Sesamoids: 4 in the feet, 6 in the hands.

**Naming:**
- Foot bones use plain names (`PP1_R`). Hand bones carry the `Hand_` prefix so they don't clash with them.
- Left limbs are **negative-scale mirrors** that share mesh data with the right side (object or rig `scale.x = -1`). This is intended.

### Coordinate frame
- Objects are in **metres**.
- Bones were built in BodyParts3D's native frame (mm, +Z up, **−Y = anterior**, **+X = subject's LEFT**). They were then
  transformed by `(v − o) × 0.97834`, where `o` and `0.97834` come from `build_torso.prepare()`. The 0.97834 scale was
  least-squares fitted to published male clavicle, sternum and scapula lengths, and it is used for the whole body.
- The body's mirror plane is **x = −0.65 mm native** (−0.636 mm built), not 0.
- The left side of most paired parts is an exact mirror of the right (or the reverse).

### Materials
- `Bone` (plus .001-.003 duplicates; harmless), `Cartilage`, `Tooth`.

### Text blocks
- `arm_controls_ui.py`, `leg_controls_ui.py`, `head_controls_ui.py`, `hand_controls_R.py`, `hand_controls_L.py`: slider panels.
- `CREDITS`: licences, attribution and the list of modifications.

---

## 5. Sources and licences (keep the CREDITS text block)

| Parts | Source | Licence |
|---|---|---|
| Spine, ribs, sternum, clavicles, scapulae, arms, pelvis, legs, lumbar spine, discs, all 22 skull bones, hyoid | **BodyParts3D 4.0** (DBCLS), per-part OBJ, "part-of" set: `partof_BP3D_4.0_obj_99.zip`, https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/ (a copy is in `7_lower/refs/a2/bp3d4/`) | CC BY 4.0. Attribution: "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International" |
| 28 teeth | BodyParts3D 4.0 **"is-a"** set (`isa_BP3D_4.0_obj_99.zip`, FJ1254-1281), copies in `8_skull/refs/a1/teeth`, `refs/a3/teeth` | CC BY 4.0 |
| Hands, feet, costal cartilages 8-10 | BodyParts3D surfaces from **Wikimedia Commons** STL files | **CC BY-SA 2.1 JP (ShareAlike)**: if the file is shared, these parts must stay under BY-SA |
| Ear ossicles (6) | **OpenEar** dataset, ear EPSILON (Sieber et al. 2019, Sci Data 6:180297), Zenodo 10.5281/zenodo.1473724 | CC BY 4.0 |

**What BodyParts3D is:**
- It comes from a 2 mm **MRI of one supine adult male**, with hand edits. It is not CT.
- So the donor's posture traits show: a supine arch, shoulder girdle and head tilt.
- Its skull meshes look partly hand-modelled, e.g. the suture serrations. Don't claim the sutures are patient-specific.

---

## 6. How the bones were built (shared pipeline)

Core library: **`testing_25_11_2026_5_torso/scripts/`**.
- `build_torso.py`: SDF fields, `prepare()` (sets `o`, `sc`), mutual splitting, `blur`, `sample`, `materials`.
- `sdf_lib.py`, `bones_lib.py`, `torso_load.py`: OBJ/STL reading.

Joint tools are in **`testing_25_11_2026_7_lower/scripts/`**: `kin.py` and `kin2.py`.
- `kin.py`: `Scene` signed distances, `facing` contact area, `floating`, slide bones.
- `kin2.py`: `Hinges`, `settle_n` contact-keeping solver, `drive_curves` (native driver curves), `limit`, the `HITS` collision snippet used by the UIs.

**Method for every bone:**
1. Turn the source mesh into a **signed-distance field** on a grid (0.25-0.4 mm) and blur it lightly.
2. **Split every touching pair along the SDF bisector**, leaving a joint gap:
   - synovial joints 0.8 mm;
   - cartilage bonds 0.3 mm;
   - skull sutures 0.3 mm;
   - teeth 0.2 mm (periodontal ligament);
   - jaw joint 1.5 mm.
   Some parts are given priority instead (tooth over jaw, palatine over maxilla, condyle over temporal).
3. Mesh it with marching cubes (openvdb) and keep the largest shell.
4. Decimate large flat bones to about 200k vertices.
5. Coarse source meshes are first refined with crease-aware Phong subdivision, `refine()` in `8_skull/scripts/skull_load.py`.

**Pipelines per part:**
- **Torso:** `5_torso/scripts/build_torso.py`, 3 passes: bones, then cartilage, then scapulae kept 2.5 mm off the ribs.
- **Arms:** `6_arms/scripts/arms_pose.py`, `build_arms.py`.
  - The donor elbow was straightened, with a carrying angle of 11°.
  - The left arm is a mirror of the right.
- **Lower body:** `7_lower/scripts/lower_load.py`, `build_lower.py`, `discs.py`, `finish.py`, `fix1.py`.
  - The coccyx is cut off the sacrum mesh.
  - The right hip and leg are mirrors of the left.
  - The femoral heads are centred in their sockets.
  - The feet are attached at ×0.962, fitted to the talus by ICP.
- **Hand:** `3_hand/scripts/build_hand.py` (+ `fix_hand.py`, `rig_fix.py`).
- **Foot:** `4_foot/scripts/build_foot.py`, `rig_foot.py`.
- **Skull:**
  - Run order: `8_skull/scripts/skull_load.py` (source edits) → `build_skull.py` (SDF build) + `carve.py` (canals, ear cavity, ossicles) → `rig_head.py` → `test_head.py`.
  - **`scripts/all.sh`** runs the full chain: build, rig (writes `sweep.json`, the jaw path), rebuild with the jaw-socket cut, rig, test. It takes about 12 min.
  - `patch1.py` to `patch6.py` are **already applied**. They are a history of fact-check fixes; do not run them again.
  - Checks: `check_skull.py`, `zoom.py` (canal open-check and close-ups), `inside_chk.py`, `ear_chk.py`, `oss_chk.py`.
- **Attaching hands:** `9_full/scripts/attach_hands.py` (+ `arm_ui_patch.py`).
  - The hand is ICP-fitted (1.4 mm rms) to its BodyParts3D STL.
  - It is mapped into the body frame with the same rigid move the arm build gave the radius.
  - A 6-DOF refit then seats the scaphoid and lunate 1.1 mm off the radius.
  - `HandRig_R` is parented to `ArmRig_R`'s `Forearm` bone. The left hand is a mirror under `ArmRig_L`.
  - **`9_full/scripts/final.sh`** rebuilds the skull, attaches the hands and runs every test, in about 25 min.

---

## 7. Movements (rigs, sliders, ranges)

**Using the sliders:**
- Open the N-panel in the 3D viewport. Its tabs are **Arms, Legs, Head, Hand R, Hand L**.
- The sliders are Python text blocks, so the user must turn on **Edit > Preferences > Save & Load > Auto Run Python Scripts**.
- In background tests, register a panel with `exec(bpy.data.texts["..."].as_string(), {"__name__": "ui"})`.

**Collision handling:**
- The sliders **"give way"**: where a pose would make bones collide, the motion is reduced step by step. Arms reduce the shoulder first, then the elbow.
- **Raw Pose Mode** can reach a few combined extremes that the sliders avoid.
- Rotation limits are Limit Rotation constraints.
- Helper `.slide` bones carry driver-solved translations, so joints stay in contact. They are locked and limited; never type values into them.

| Rig / panel | Controls (slider range) | Notes |
|---|---|---|
| `ArmRig_R/L` ("Arms") | Raise forward −40…110°, Raise sideways −8…100°, Twist upper arm −60…45°, Bend elbow 0…142°, Turn palm down (pronation) 0…140° | Shoulder is a ball joint with rotation order **YZX**. The elbow is a hinge on the trochlea; the radius has its own shift and DRUJ axis. The scapula and clavicle do **not** move, so raising tops out around 100-110°. |
| `HandRig_R/L` ("Hand R/L") | Curl index/middle/ring/little 0…1, Spread −0.3…1, Thumb curl 0…1, Thumb opposition −1…1; presets Fist/Open/Point/Relaxed | **No wrist flexion** (the carpals are fixed to the rig root); the hand turns with the forearm. The thumb gives way instead of entering a finger. |
| `LegRig_R/L` ("Legs") | Hip forward −17…110°, Hip sideways −20…40°, Hip twist −33…33°, Bend knee 0…135°, Ankle (toes up) −40…15°, Heel evert −10…5°, Toes up −40…40°, Toe curl 0…1 | Hip ball joint uses **YZX**. The knee is 5-DOF guided: rollback, two compartments and internal rotation. The patella tracks with 6 DOF at constant tendon length. The ankle axis is 8° oblique. Subtalar +Y = inversion. `FootRig` sits under `LegRig` (`Ankle.slide`). |
| `SkullRig` ("Head") | Open jaw 0…34°, Nod −4.5…9° (forward +), Turn head −38…38° | Jaw: rotation plus a solved condyle glide (about 13 mm forward at 34°, interincisal opening about 48-50 mm). The jaw-socket roof is carved along this path. Turn: C1 rotates on the dens (36°) and the head 2° more. Nod is limited when the mouth is wide open. The hyoid follows head turns. |

**Not movable:** scapula and clavicle, spine (including the neck below C1), ribs, midfoot, tibiofibular joint, wrist.

---

## 8. Tests (all pass on the final file)

Run them headless on `9_full/human_skeleton_full.blend`. `final.sh` runs them all.

| Test script | What it checks | Result |
|---|---|---|
| `8_skull/scripts/test_head.py` | 237 poses: sweeps, grid corners, 60 random, 16 raw Pose-Mode corners. Exact triangle overlap between groups; TMJ, C0-C1 and C1-C2 opening and facing area | 0 fails |
| `9_full/scripts/test_full.py` | The hand test on each attached hand (128 poses each); 118 arm+hand poses against every other bone in the body; wrist gaps | 0 fails |
| `6_arms/scripts/test_arms.py` (run from `7_lower/scripts`) | 160 poses per side; contact ≥70%; mirror | 0 fails, mirror 0.0 mm |
| `7_lower/scripts/test_legs.py` | 130 poses per side; joint opening, contact ≥30%, motion direction, mirror | 0 fails, mirror 0.0014 mm |
| `8_skull/scripts/check_skull.py` | Exact triangle overlaps among the 57 skull parts + C1-C5 at rest | 0 |
| `8_skull/scripts/zoom.py` | All 18 carved canals open along their axis | 18/18 |

---

## 9. Known limitations (disclose them; don't "rediscover" them as new bugs)

**Skull:**
- **Eye sockets:** about 39 mm tall against a norm of 34 (+3 SD).
- **Eardrum:** 45° instead of the textbook 55° to the canal floor. Rotating the ossicles (`ROLL` in `carve.py`) at −3°…−14° made stray tunnels into the jaw socket, so it was kept at 0.
- **Too thick:** the lacrimal, nasal and palatine bones and the conchae (an MRI-source trait).
- **Jaw:** a little narrow. It was widened 4 mm per side already; bicondylar width is 112 mm.
- **Teeth:** the canines meet end-on; the upper lateral incisor crowns are wide.
- **Sinuses:** there are no frontal or sphenoid sinuses.
- **Built, not scanned:**
  - The middle-ear cavity (about 0.5 cm³), the inner ear (the footplate faces solid bone) and the jaw socket.
  - All canals: optic, hypoglossal, jugular, carotid, spinosum, stylomastoid/facial, infraorbital canal and groove, and incisive.
  - The infraorbital rim and the tooth sockets.
- **Ossicles:** the stapes is 0.5 mm too tall with a narrow footplate.
- **Jaw joint:** during opening, the joint surfaces in close contact shrink to about 21% of rest. The lateral pole opens to about 4-5 mm. The cartilage disc would fill this.
- **Small holes:** a few small handles remain unexplained in the sphenoid, maxillae and frontal (genus 10 / 5-6 / 1).
- **Asymmetry:** the left maxilla is mirrored from the right (the original was faulty); the left nasal is shifted.

**Body (donor traits, kept):**
- **Lower spine:** the L4/5 and L5/S1 disc wedges are reversed, and the L3/4 and L5/S1 facet joints are wide.
- **Knee:** the joint line is oblique, and the medial tibial slope is steep.
- **Ankle:** the medial malleolus is short.
- **Torso and arms:**
  - The rib cage is narrow, and the shoulder girdle shows the supine posture.
  - The arms are about 5% short relative to the femur (UNVERIFIED).
- **Foot:** the arch is non-weight-bearing.

**Wrist:**
- The triquetrum-ulna gap varies from 2 to 9 mm with pronation, a space the cartilage disc (TFCC) would fill.
- There is no wrist bending.

**Review status:** the round-2 fixes and the hand attachment have passed the tests above but **were not fact-checked again**.

---

## 10. Gotchas learned the hard way

- **Long bash heredocs fail in this shell.** Write scripts to files with the Write tool, then run them.
- **Inline `# comments` swallow code.** When editing one-liners by string replacement, don't put a `# comment` in the
  middle of a line: it silently disabled all canal carving once, and part of the ear carve once.
- **Min-distance tests miss dislocations.** Also test facing contact area, the corners of the limits, motion direction,
  dense in-between poses (solver keys) and raw Pose-Mode corners.
- **Ball joints:** use rotation order **YZX**.
- **Mirrors:** a mirrored rig is the same armature with `scale.x = -1`; never flip control signs for the left side.
- **Driver cycles:** a rotation→location driver on the *same* bone makes a dependency cycle, so use a child `.slide` bone.
- **False penetration readings.** Nearest-normal sign tests give false penetrations at thin or acute geometry (seen in the
  ossicles, Coccyx/Sacrum and Disc_L5). Confirm with `BVHTree.overlap` or ray parity before "fixing".
- **Level-set saturation.** openvdb level sets saturate at about 2.25 mm (9 voxels × 0.25), so keep smooth-min radii
  below 1.5 or box edges show as ruled lines.
- **Palate halves:** split mirrored palate halves on the midline plane, not on the bisector.
- **Cost of skull edits:** they change canal topology. After any skull change, check genus per bone (`build_log.txt`),
  run `zoom.py` and `inside_chk.py`, and rerun `test_head.py`.
- **BodyParts3D quirks:**
  - The "part-of" set has no teeth; they are only in the "is-a" set.
  - The hyoid is duplicated (FJ2772 = FJ3201).
  - The left maxilla is faulty.
  - The skull is mirrored about x = −0.65.
- **Hand STL units.** The `REF_BP3D` objects in the hand and foot files hold raw STL vertex coordinates in **mm**
  (object scale 0.001). When it is appended without linking, read `v.co` directly.
- **Heavy file.** It is about 26.9 M triangles (23.0 M unique), and some test scripts take 10-20 min. Run them with `run_in_background`.

---

## 11. Sensible next steps (none started)

1. **Fact-check round 3** on the final file (3 agents), covering the hand attachment and the round-2 fixes.
2. **Wrist joint** (radiocarpal and midcarpal flexion/deviation) with collision-tested sliders.
3. **Scapulothoracic and clavicle motion**, so the arms can go overhead.
4. **Spine and neck flexion and rotation**, with the ribs and discs following. This is the biggest job.
5. **Donor-trait fixes** if anatomical accuracy matters: orbit height, eardrum angle without stray tunnels, sinuses,
   lumbar disc wedges, knee joint line.
6. Optional: rebuild the CC BY-SA parts (hands, feet, costal cartilages 8-10) from BodyParts3D 4.0 OBJs, so the
   whole file is CC BY 4.0.
