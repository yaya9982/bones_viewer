cd C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts; python skull_load.py >/dev/null || exit 1
/d/blender.exe -b ../../testing_25_11_2026_7_lower/human_skeleton.blend --python build_skull.py > ../build_stdout.txt 2>&1; grep -E "cavity|pieces|DONE" ../build_log.txt | grep -vE "Tooth_" | cut -c1-110 ; grep -A8 Traceback ../build_stdout.txt; /d/blender.exe -b ../human_skeleton_stage3.blend --python check_skull.py -- render s3_ 2>&1 | grep -vE "^(Saved|Time|Blender|$|[0-9:.]+ |scripts)"
cd ..; python -c "
from PIL import Image
for nm,K in(('A',('front','left','q','base','top','back')),('B',('inside','teeth','mand','max','oss','ear'))):
    o=Image.new('RGB',(2100,1400))
    for i,k in enumerate(K): o.paste(Image.open('renders/s3_%s.png'%k).convert('RGB').resize((700,700)),((i%3)*700,(i//3)*700))
    o.save('renders/s3_sheet%s.png'%nm)"
