"""Contact sheet of the test frames: preview/t/t*.png -> preview/sheet.png (4 columns, labelled frame + time)."""
import glob
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
files = sorted(glob.glob(os.path.join(HERE, 'preview', 't', 't*.png')))
if not files:
    sys.exit('no test frames in preview/t')
cols = 4
ims = [Image.open(f).convert('RGB') for f in files]
w, h = ims[0].size
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w, rows * h), (20, 20, 20))
d = ImageDraw.Draw(sheet)
for i, (f, im) in enumerate(zip(files, ims)):
    n = int(re.findall(r'(\d+)\.png$', f)[0])
    x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(im, (x, y))
    d.rectangle([x, y, x + 120, y + 15], fill=(0, 0, 0))
    d.text((x + 4, y + 2), f'f{n}  t={(n - 1) / 24:.2f}s', fill=(255, 255, 255))
sheet.save(os.path.join(HERE, 'preview', 'sheet.png'))
print('sheet', sheet.size, len(ims), 'frames')
