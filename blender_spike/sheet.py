"""Contact sheet generator comparing headless Blender renders with POV-Ray references.

Usage:
  python blender_spike/sheet.py 270 290 310 ...

Runs blender.exe once with scene.py for the specified frames at 480x270, then
writes blender_spike/out/sheet.png:
  For each frame:
    Blender image on the left, POV-Ray reference on the right (when that file exists),
    labelled with the frame number and Blender render seconds, 2 pairs per row.
Copies the layout style of not_yet/contact.py.
"""

import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER_EXE = os.path.join(HERE, 'blender', 'blender.exe')
SCENE_PY = os.path.join(HERE, 'scene.py')
OUT_DIR = os.environ.get('SHEET_OUT') or os.path.join(HERE, 'out')  # per-worker output folder (parallel agents)
REF_POV_DIR = os.path.join(HERE, 'ref_pov')

_FRAME_RE = re.compile(r'FRAME\s+(\d+)\s+RENDER_SECONDS\s+([\d\.]+)')


def main():
    if len(sys.argv) > 1:
        frames = [int(arg) for arg in sys.argv[1:] if arg.isdigit()]
    else:
        frames = [310]

    if not frames:
        sys.exit("Usage: python blender_spike/sheet.py <frame1> <frame2> ...")

    os.makedirs(OUT_DIR, exist_ok=True)
    render_times = {}

    # Run Blender if executable exists
    if os.path.isfile(BLENDER_EXE):
        frame_args = ",".join(str(f) for f in frames)
        cmd = [
            BLENDER_EXE,
            "-b",
            "-P",
            SCENE_PY,
            "--",
            "--frames",
            frame_args,
            "--res",
            os.environ.get("SHEET_RES", "480x270"),
            "--outdir",
            OUT_DIR,
        ]
        print("Running Blender:", " ".join(cmd))
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(proc.stdout)

        for line in proc.stdout.splitlines():
            m = _FRAME_RE.search(line)
            if m:
                fn = int(m.group(1))
                sec = float(m.group(2))
                render_times[fn] = sec
    else:
        print(f"NOTE: Blender executable not found at {BLENDER_EXE}.")
        print("Looking for pre-existing rendered frames in out/...")

    # Load images and determine dimensions
    pairs = []
    sample_w, sample_h = 480, 270

    for f in frames:
        blender_img_path = os.path.join(OUT_DIR, f"b{f:04d}.png")
        pov_img_path = os.path.join(REF_POV_DIR, f"p{f:04d}.png")

        # Blender image
        if os.path.isfile(blender_img_path):
            im_blender = Image.open(blender_img_path).convert('RGB')
            sample_w, sample_h = im_blender.size
        else:
            im_blender = Image.new('RGB', (sample_w, sample_h), (35, 35, 45))
            d_tmp = ImageDraw.Draw(im_blender)
            d_tmp.text((20, sample_h // 2), f"b{f:04d}.png missing", fill=(200, 100, 100))

        # POV-Ray reference image
        if os.path.isfile(pov_img_path):
            im_pov = Image.open(pov_img_path).convert('RGB')
            if im_pov.size != (sample_w, sample_h):
                im_pov = im_pov.resize((sample_w, sample_h), Image.Resampling.LANCZOS)
        else:
            im_pov = Image.new('RGB', (sample_w, sample_h), (25, 25, 30))
            d_tmp = ImageDraw.Draw(im_pov)
            d_tmp.text((20, sample_h // 2), f"p{f:04d}.png (no ref)", fill=(120, 120, 140))

        pairs.append((f, im_blender, im_pov))

    # 2 pairs per row => 4 images per row (Blender, POV, Blender, POV)
    pairs_per_row = 2
    row_count = (len(pairs) + pairs_per_row - 1) // pairs_per_row
    sheet_w = sample_w * 2 * pairs_per_row
    sheet_h = sample_h * row_count

    sheet = Image.new('RGB', (sheet_w, sheet_h), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)

    for idx, (frame_num, im_blender, im_pov) in enumerate(pairs):
        row = idx // pairs_per_row
        col = idx % pairs_per_row

        pair_x = col * (sample_w * 2)
        pair_y = row * sample_h

        # Paste Blender image on the left of the pair
        bx, by = pair_x, pair_y
        sheet.paste(im_blender, (bx, by))

        # Paste POV reference image on the right of the pair
        px, py = pair_x + sample_w, pair_y
        sheet.paste(im_pov, (px, py))

        # Label Blender image
        sec = render_times.get(frame_num, 0.0)
        lbl_blender = f"f{frame_num:04d} Blender {sec:.2f}s" if sec > 0.0 else f"f{frame_num:04d} Blender"
        draw.rectangle([bx, by, bx + 175, by + 18], fill=(0, 0, 0))
        draw.text((bx + 4, by + 2), lbl_blender, fill=(255, 255, 255))

        # Label POV-Ray reference
        draw.rectangle([px, py, px + 120, py + 18], fill=(0, 0, 0))
        draw.text((px + 4, py + 2), f"f{frame_num:04d} POV-Ray", fill=(255, 255, 255))

    sheet_out_path = os.path.join(OUT_DIR, 'sheet.png')
    sheet.save(sheet_out_path)
    print(f"Saved contact sheet: {sheet_out_path} ({sheet.size[0]}x{sheet.size[1]}, {len(pairs)} frame pairs)")


if __name__ == '__main__':
    main()
