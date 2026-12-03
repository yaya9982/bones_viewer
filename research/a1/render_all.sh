#!/bin/sh
# Render whole + zoom views of exported GLBs (draco files also test the decode round trip).
cd "$(dirname "$0")"; mkdir -p renders
for f in skull_r1.0_none skull_r0.1_draco skull_r0.03_draco skull_r0.03_f2000_draco; do
  /d/blender.exe -b --factory-startup --python render_glb.py -- out/$f.glb renders/$f Stapes_R 2>&1 | grep -E "IMPORTED|RENDERDONE|ZOOM|Error"
done
for f in hand_r_r1.0_none hand_r_r0.1_draco hand_r_r0.03_draco hand_r_r0.03_f2000_draco; do
  /d/blender.exe -b --factory-startup --python render_glb.py -- out/$f.glb renders/$f Hand_DP5_R 2>&1 | grep -E "IMPORTED|RENDERDONE|ZOOM|Error"
done
/d/blender.exe -b --factory-startup --python render_glb.py -- gp/skull_knkeccsi003.glb renders/gltfpack_skull_si003 Stapes_R 2>&1 | grep -E "IMPORTED|RENDERDONE|ZOOM|Error"
