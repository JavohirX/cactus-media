"""Print 'first last' for every run of frames that needs a depth pass (aperture > 0 in anim/post.json)."""
import json
import os
frames = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'anim', 'post.json')))['frames']
runs, start = [], None
for f in frames:
    need = f['aper'] > 0
    if need and start is None:
        start = f['frame']
    if not need and start is not None:
        runs.append((start, f['frame'] - 1)); start = None
if start is not None:
    runs.append((start, frames[-1]['frame']))
for a, b in runs:
    print(a, b)
