# Trunk muscles fact-check (3 agents, reworded prompts, read-only), 2026-12-05
Sources: Bartleby Gray's retired; agent B used the local Gray 1918 OCR (research/a3/gray1918/gray1918.txt, archive.org); others Wikipedia (secondary).

All 3 agreed (VERIFIED code/logs):
1. LongusColli silently dropped: right files FJ1557M/1600M/1601M not in zip -> loop skipped the muscle incl. its real left files. FIXED: right = mirror of left; skipped muscles now logged; test lists EXP muscles not built.
2. Attachment test lenient (closest vertex of whole mesh, not end_gaps; wide lists; 12 muscle types untested). FIXED: end_gaps per end, EXP for Spinalis/Rotatores/Interspinales/Intertransversarii/LevCostLongi; test logs untested muscles. Landmark-level check not done (disclosed).
3. ~half of trunk muscles are 'Static' (never move) and poses only drive jaw/nod/turn. NOT A BUG: spine, ribs, pelvis, scapula, clavicle are static in this skeleton (no spine/breathing/shoulder rig). Disclosed. Agent C said trapezius' scapula end moves with ArmRig - REJECTED: scapula is not parented to ArmRig (checked earlier, PROGRESS).
4. Jaw/hyoid weight leaks into omohyoid, scalenes, SCM, trapezius, eye muscles (likely cause of omohyoid 464 inside verts at jaw34). FIXED: make_and_rig(deny=...) - only digastric/mylohyoid/geniohyoid/platysma may take mandible weight, only hyoid muscles hyoid weight.
B: right digastric lacked intermediate tendon FJ1581. FIXED.
C (VERIFIED in 7_lower/scripts/lower_load.py): model hips built from FJ3288 (donor LEFT), and L4-coccyx lowered 3 mm; TPS anchors assumed unmoved and left hip used mirrored FJ3152. FIXED: HipBone_L ICP from FJ3288; Sacrum/Coccyx/L4/L5 anchors carry the -3 mm.
EXP fixes: LongusColli insertion C1-C6, IliocostalisCervicis ribs 3-6, IliocostalisThoracis upper 6 ribs, diaphragm vertebrae are origins (insertion = central tendon).
Not fixed / disclosed: BP3D 'M' mirror plane x=0 vs skeleton plane x=-0.65 (~1.3 mm L offset; trapezius L|R 24-vert overlap); mylohyoid 0.29 volume (thin sheet, voxel measure partly artifact - recheck after deny fix); SDF cut >30 % on geniohyoid/spinalis/interspinales cervicis; external anal sphincter (FJ1450, FJ2543, FJ2548) not built; diaphragm source not watertight.
Disagreements: docstring "spine not re-posed" vs lower_load 3 mm drop -> lower_load wins (code read). Diaphragm ribs: Wikipedia infobox 6-12 vs text 7-10 -> test uses ribs 7-12 (any-of, no geometry effect). Omohyoid 5.2 mm: Gray says origin sometimes the superior transverse ligament (not modelled) -> accepted as anatomical.
