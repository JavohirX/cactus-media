"""Encode a rendered frame folder to MP4 and build a contact sheet of every Nth frame (for judging motion from stills).

usage: python blender_spike/make_clip.py <frames_dir> <first_frame> <last_frame> <out.mp4> [sheet_step=6]
Frames are named b<4-digit>.png (scene.py output). 24 fps, H.264, yuv420p.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

d, first, last, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
step = int(sys.argv[5]) if len(sys.argv) > 5 else 6

subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-start_number", str(first),
                "-i", os.path.join(d, "b%04d.png"), "-frames:v", str(last - first + 1),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out], check=True)
print("encoded", out, os.path.getsize(out) // 1024, "KB")

frames = list(range(first, last + 1, step))
cols = 5
th = 270
tw = 480
rows = (len(frames) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
dr = ImageDraw.Draw(sheet)
for i, f in enumerate(frames):
    im = Image.open(os.path.join(d, f"b{f:04d}.png")).convert("RGB").resize((tw, th), Image.LANCZOS)
    x, y = (i % cols) * tw, (i // cols) * th
    sheet.paste(im, (x, y))
    dr.rectangle([x, y, x + 110, y + 15], fill=(0, 0, 0))
    dr.text((x + 4, y + 2), f"f{f}  t={(f - 1) / 24:.2f}s", fill=(255, 255, 255))
sp = os.path.splitext(out)[0] + "_sheet.png"
sheet.save(sp)
print("sheet", sp, sheet.size, len(frames), "frames")
