# Contact sheet: rows = files, cols = whole/zoom, labelled.
import sys, os
from PIL import Image, ImageDraw
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'renders')
for group, names in [('skull', ['skull_r1.0_none', 'skull_r0.1_draco', 'skull_r0.03_draco', 'skull_r0.03_f2000_draco', 'gltfpack_skull_si003']),
                     ('hand', ['hand_r_r1.0_none', 'hand_r_r0.1_draco', 'hand_r_r0.03_draco', 'hand_r_r0.03_f2000_draco'])]:
    S = 450; sheet = Image.new('RGB', (S * len(names), S * 2), 'white'); dr = ImageDraw.Draw(sheet)
    for i, n in enumerate(names):
        for j, v in enumerate(['whole', 'zoom']):
            p = os.path.join(d, f'{n}_{v}.png')
            if os.path.exists(p): sheet.paste(Image.open(p).convert('RGB').resize((S, S)), (i * S, j * S))
        dr.text((i * S + 8, 8), n, fill='black')
    sheet.save(os.path.join(d, f'sheet_{group}.png'))
