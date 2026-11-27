"""Encode the claymation poses to MP4 at 24 fps, every pose held for two frames (stop-motion on twos).

usage: python blender_spike/encode_clay.py [poses_dir=blender_spike/out_clay] [out.mp4=blender_spike/not_yet_clay.mp4] [sheet_step=24]
Poses are b0001.png, b0003.png, ... (odd frames). They are hard-linked under sequential names, then ffmpeg reads them at 12 fps and
duplicates every frame to 24 fps. Also writes a contact sheet of every `sheet_step`-th pose (default 24 = twice a second).
"""
import glob
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
poses_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out_clay")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "not_yet_clay.mp4")
step = int(sys.argv[3]) if len(sys.argv) > 3 else 24

files = sorted(glob.glob(os.path.join(poses_dir, "b*.png")))
if not files:
    sys.exit("no poses in " + poses_dir)
seq = os.path.join(poses_dir, "_seq")
os.makedirs(seq, exist_ok=True)
for f in glob.glob(os.path.join(seq, "*.png")):
    os.remove(f)
for i, f in enumerate(files, 1):
    dst = os.path.join(seq, f"p{i:04d}.png")
    try:
        os.link(f, dst)
    except OSError:
        import shutil
        shutil.copyfile(f, dst)
print(len(files), "poses")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "12", "-i", os.path.join(seq, "p%04d.png"),
                "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", out], check=True)
print("encoded", out, os.path.getsize(out) // 1024, "KB")

pick = files[::max(1, step // 2)]
cols, tw, th = 6, 400, 225
rows = (len(pick) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
d = ImageDraw.Draw(sheet)
for i, f in enumerate(pick):
    n = int(os.path.basename(f)[1:5])
    im = Image.open(f).convert("RGB").resize((tw, th), Image.LANCZOS)
    x, y = (i % cols) * tw, (i // cols) * th
    sheet.paste(im, (x, y))
    d.rectangle([x, y, x + 105, y + 14], fill=(0, 0, 0))
    d.text((x + 3, y + 2), f"f{n} t={(n - 1) / 24:.1f}s", fill=(255, 255, 255))
sp = os.path.splitext(out)[0] + "_sheet.png"
sheet.save(sp)
print("sheet", sp, sheet.size, len(pick), "poses")
