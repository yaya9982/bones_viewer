# Arms fact-check B: deformation
Written down from the agent's summary. Data: audit.py with audit.txt and audit.json, the diag_*.txt files and flex_*.png in this folder.

1. Attachments slide off the bone in extreme poses (median / p95 mm).
   - Elbow 142 + palm 140: supinator origin 9.7 / 15.6, triceps medial insertion 7.5 / 12.0. 24 ends have p95 > 3 mm.
   - Side 100 + twist -60: biceps short head and coracobrachialis about 10 mm off the coracoid.
2. Defects already present at rest:
   - Shrinkwrap spikes: left pectoralis vertex thrown 133 mm (SW_SternumBody), pectoralis abdominal 65 mm, serratus 13.6 mm.
   - The HandRig at all sliders 0 is not at identity (PP1 0.28, MP2 0.35).
3. Left pronator teres humeral head turns inside out (signed volume -0.139); the right never drops below 0.61. 10-15k new self-intersecting face pairs in elbow and palm poses plus a fist.
4. Muscle-muscle penetration in poses: right side goes from 3,303 vertices at rest to 18,409 (supinator in brachioradialis).
5. Volume never fails the test: 57 of 116 muscles fall outside 0.8-1.25 (pronator quadratus 0.23, triceps medial head 2.37).
6. Bone penetration numbers confirmed: 23 of 24 pose-side cases match exactly, at most 1.04 mm. Exception: one combined pose puts the hand through the chest, because the rig has no joint limits for combined poses.
7. The scapula and clavicle never move (shoulder rhythm missing; UNVERIFIED as a defect).
Renders: folds at the elbow crease, small holes near the olecranon, and finger tendons forming loops away from the fingers in a fist.
