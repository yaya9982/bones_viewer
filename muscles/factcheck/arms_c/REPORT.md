# Arms fact-check C: pipeline and claims
Written down from the agent's summary. Raw data: fidelity.json, rig.json, lost.json and fc_*.py in this folder.

1. HIGH: the left arm deforms differently from the right.
   - Voxel volume at elbow 142: FCR R 21.7 vs L 12.5 cm³; triceps medial head R 131 vs L 106 cm³.
   - The bones mirror exactly. A mirrored copy of the right mesh with its weights, driven by ArmRig_L, matches the right within 0.03 cm³.
   - So the cause is the left side's own SDF and weights (average weight difference 0.02-0.04).
   - The test's L/R p95 of 0.65 mm is measured at rest pose only.
2. HIGH: tendons are cut into loose pieces.
   - Pieces, source to final: ExtensorDigitorum 1 to 7 (finger tendons of 52-120 mm detached), FDP 6 to 10, EPL 1 to 4, EPB 1 to 3.
   - The FDP that "reaches DP3" is a detached fragment.
3. MED: lumbrical distal tendons are lost: length 84% of source, gaps up to 19.4 mm. These tendons are 0.19-1.33 mm thick, so the 0.5 mm voxels miss them.
4. MED: the test's signed volume breaks on self-intersection (pronator teres humeral head L: 1.48 signed vs 8.88 cm³ by voxels). The triceps medial head ×2.37 is real: DQS 107 vs LBS 76.5 cm³ at elbow 90, from 55 at rest.
5. MED: subscapularis loses 21%, because its source overlaps serratus anterior by 18 cm³.
6. LOW:
   - In tps_field, the prefix "C" also matches Clavicle_R (about 0.5 mm effect).
   - Docs don't match code: keep_mm3 is 0.5 in code but 2 in the docs; proxies are 20k faces in code but 8k in the docs.
   - No bugs in mirroring, units or weight sums.

Fidelity:
- Median distance from source to final is 0.06-0.6 mm.
- Large-muscle volume ratio is 0.91-0.99.
- Large p95 gaps are the intended removal of muscle inside bone.
- All 60 FJ ids are correct.
- Unused files: FJ1471 flexor retinaculum, FJ1476 interosseous membrane.

Claims:
- CC BY 4.0 is VERIFIED (https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html; attribution required). The licence changed on 2025-02-27 and covers the whole database (update.html).
- Blender weight normalisation, DQS and Shrinkwrap OUTSIDE: VERIFIED.
