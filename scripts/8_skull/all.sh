cd C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull
bash scripts/run.sh > run1.txt 2>&1; tail -30 run1.txt | cut -c1-600
F='^(Saved|Blender|$|[0-9:.]+ |scripts|Info)'
/d/blender.exe -b human_skeleton_stage3.blend --python scripts/rig_head.py 2>&1 | grep -vE "$F"
bash scripts/run.sh > run2.txt 2>&1; grep -E "^(Temporal|Mandible|Maxilla|PARTS|smallest|not touching|AO|tooth|ear)" run2.txt | cut -c1-500; grep -E "Mandible  |Maxilla_[LR]  " build_log.txt | cut -c1-120
/d/blender.exe -b human_skeleton_stage3.blend --python scripts/rig_head.py 2>&1 | grep -vE "$F"
/d/blender.exe -b human_skeleton.blend --python scripts/test_head.py 2>&1 | grep -vE "$F"
