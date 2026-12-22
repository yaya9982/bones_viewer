# Arms fact-check A: anatomy
Written down from the agent's summary; the agent could not write files.

Reference: Gray 1918, https://archive.org/download/anatomyofhumanbo1918gray/anatomyofhumanbo1918gray_djvu.txt

All findings are measured on the stage1 file at rest pose with factcheck/arms_a/*.py.

OK:
- 48 of 58 right-arm muscles touch exactly the bones Gray names (within 1.5 mm).
- No muscle is on the wrong side.
- Rest-pose penetration is at most 9 vertices, 0.5 mm deep.
- Built/raw volume ratio is 0.60-1.05 for every muscle.

Errors, most severe first:
1. HIGH: thumb short muscles stop short of PP1.
   - Gaps (mm): APB 6.7, FPB deep 7.4, FPB superficial 3.7, AddPoll oblique 4.5, AddPoll transverse 2.1.
   - APB lies on the radius.
   - Cause: the PP1 refit was rejected at build time.
2. MED-HIGH: subscapularis is 37.9 cm³ against 110-165 cm³ on MRI (PMC4967276); only 4.5% of its vertices are within 2 mm of the scapula, and it rests on ribs 4-7. Supraspinatus is 29 against about 50 cm³. Both come from the source data.
3. MED: extensor digitorum has no terminal slips (ends 11-29 mm short of DP2-5).
4. MED: the test measures the closest vertex of the whole muscle for both ends, and grouping heads hides gaps. Biceps short head ends 39.7 mm from the radius and FCU ulnar head 29.6 mm from the pisiform (both fine anatomically, through common tendons). Every bone in the EXP table agrees with Gray.
5. LOW-MED: rhomboids sit one vertebra too high, as in the raw BP3D data.
6. LOW:
   - Serratus anterior: rib 1 is 1.9 mm away.
   - FCR: its MC3 slip is missing.
   - 18 muscle pairs overlap at rest (largest FDS with palmaris longus, 303 vertices).
7. Naming: FlexorPollicisBrevis is FJ1469, the deep head.

Inventory:
- Missing: latissimus dorsi and palmaris brevis (not in BP3D), and subanconeus.
- Trapezius and omohyoid are in the trunk stage, rigged to SkullRig only, so they will not follow the scapula.

Source conflict: FPB deep head origin. Gray 1918 gives MC1; modern texts give trapezoid and capitate.
