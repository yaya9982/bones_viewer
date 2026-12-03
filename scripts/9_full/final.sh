cd C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull
bash scripts/all.sh > all.txt 2>&1; echo "== skull"; grep -E "^(PARTS|RESULT|rest moved|Error|Trace)" all.txt | cut -c1-300; grep -E "^(Frontal|Parietal_L|Sphenoid|Maxilla_L|Maxilla_R|Temporal_L|Mandible) " build_log.txt | sed -E 's/ cut .*//' | cut -c1-120
/d/blender.exe -b human_skeleton_stage3.blend --python scripts/zoom.py 2>&1 | grep -cE "open along"; /d/blender.exe -b human_skeleton_stage3.blend --python scripts/inside_chk.py 2>&1 | grep INSIDE | awk '{s+=$3} END {print "ossicle verts inside bone:", s}'
cd ../testing_25_11_2026_9_full; echo "== attach"; /d/blender.exe -b ../testing_25_11_2026_8_skull/human_skeleton.blend --python scripts/attach_hands.py 2>&1 | grep -E "hand ->|refit|mirror check|SAVED|Error|Trace|line [0-9]" | cut -c1-400
echo "== tests"; F=human_skeleton_full.blend
/d/blender.exe -b $F --python scripts/test_full.py -- C:/Users/USER/AppData/Local/Temp/hf.json 2>&1 | grep -E "FAIL|RESULT|Error|Trace" | cut -c1-300 | tail -25 &
/d/blender.exe -b $F --python ../testing_25_11_2026_8_skull/scripts/test_head.py 2>&1 | grep -E "FAIL|RESULT|Error" | cut -c1-300 &
(cd ../testing_25_11_2026_7_lower/scripts; /d/blender.exe -b ../../testing_25_11_2026_9_full/$F --python test_legs.py -- C:/Users/USER/AppData/Local/Temp/legs.json 2>&1 | grep -E "FAIL|RESULT|Error" | cut -c1-200) &
(cd ../testing_25_11_2026_7_lower/scripts; /d/blender.exe -b ../../testing_25_11_2026_9_full/$F --python ../../testing_25_11_2026_6_arms/scripts/test_arms.py -- C:/Users/USER/AppData/Local/Temp/arms.json 2>&1 | grep -E "FAIL|RESULT|Error" | cut -c1-200) &
wait; echo ALLDONE
