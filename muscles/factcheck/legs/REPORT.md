# Leg muscles fact-check (3 agents, reworded prompts, read-only), 2026-12-04
Sources: Bartleby Gray's 1918 is retired, Wikisource 404 -> anatomy checked against Wikipedia (quoting Gray's) + local BP3D tables only.

Agreed by all 3 (VERIFIED from code/logs):
1. hipa-20: left leg never moved (leg_ui collision guard scales hip to 0 when both legs posed together). -> test_legs poses one leg at a time, logs hip_reached.
2. Attachment test is lenient: any vertex of the outer 20 %% within 3 mm of any listed bone; gaps sit at the 0.5 mm SDF margin. -> added missing ends (Plantaris->Calcaneus, BFShortHead->Fibula, ITT origin HipBone, Soleus+tendon alone, EDL MP5/DP5). Landmark-level check NOT done (disclosed).
3. add_stretch keep/drop scored before the 60 mm mask fix and with a sign-only inside test (wrong at thin edges: GastrocMed 326 vs 0 in test). -> parity_inside, rerun.
4. Keep rule allows +10 inside verts/muscle (docstring said none); scoring poses overlap test poses (in-sample). -> docstring fixed; disclosed.
A/B: left stretch weights not mirrored (sync_lr ran before add_stretch). -> sync_lr at end of add_stretch.
B: 60 mm mask could re-create spikes, no metric. -> strain_max per pose added.
C: unparented end pins muscle in space -> skipped. No toe/sub scoring poses -> added. Rerun created MusRig.001 -> rerun-safe cleanup (also no longer deletes other region's MusEnd empties).
C: Stretch To has no roll control (twist not carried) -> not fixed, disclosed.

Anatomy: all 61 FJ mappings correct (VERIFIED vs isa_element_parts.txt). Missing in BP3D 4.0 (data gap): extensor digitorum brevis, dorsal interossei of foot, psoas minor, articularis genus. Unused: FJ1392 interosseous membrane, FJ1424 long plantar ligament.
Disagreement: FHB origin - Gray's (cuboid + lateral cuneiform) vs Wikipedia infobox (cuneiforms). Resolved: test accepts both (any-of list); no geometry consequence.
Real failures confirmed: EHL insertion 7.5 mm (toe-1 refit 11 deg), sartorius insertion 4.7 mm.
