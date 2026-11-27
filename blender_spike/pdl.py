"""Parallel, resumable range downloader with sha256 check, for a link that stalls.
usage: pdl.py URL OUT SHA256 [workers]
Chunks are 1 MiB part files; a chunk keeps its partial progress (.tmp, appended) so a stalled or reset connection
resumes where it stopped instead of re-fetching the chunk. Safe to kill and restart at any time.
"""
import hashlib, os, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

url, out, want = sys.argv[1], sys.argv[2], sys.argv[3].lower()
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
CH = 1 << 20  # 1 MiB chunks (keep: existing .parts directories depend on it)
parts = out + ".parts"
os.makedirs(parts, exist_ok=True)

size = int(urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30).headers["Content-Length"])
n = (size + CH - 1) // CH

def fetch(i):
    lo, hi = i * CH, min(size, (i + 1) * CH) - 1
    need = hi - lo + 1
    p = os.path.join(parts, f"{i:05d}")
    tmp = p + ".tmp"
    if os.path.exists(p) and os.path.getsize(p) == need:
        return
    for _ in range(2000):
        have = os.path.getsize(tmp) if os.path.exists(tmp) else 0
        if have >= need:
            break
        try:
            r = urllib.request.Request(url, headers={"Range": f"bytes={lo + have}-{hi}"})
            with urllib.request.urlopen(r, timeout=15) as resp, open(tmp, "ab") as f:
                while True:
                    buf = resp.read(16384)
                    if not buf:
                        break
                    f.write(buf)
        except Exception:
            time.sleep(0.5)
    if os.path.exists(tmp) and os.path.getsize(tmp) == need:
        os.replace(tmp, p)
    else:
        raise RuntimeError(f"chunk {i} incomplete")

def have_bytes():
    return sum(os.path.getsize(os.path.join(parts, x)) for x in os.listdir(parts))

stop = threading.Event()
def report():
    t0, b0 = time.time(), have_bytes()
    last_t, last_b = t0, b0
    while not stop.wait(15):
        b, t = have_bytes(), time.time()
        inst = (b - last_b) / 1e3 / (t - last_t)
        avg = (b - b0) / 1e3 / (t - t0)
        eta = (size - b) / 1e3 / max(avg, 0.1) / 60
        print(f"{b/1e6:.0f}/{size/1e6:.0f} MB {b/size*100:.0f}%  now {inst:.0f} KB/s  avg {avg:.0f} KB/s  eta {eta:.0f} min", flush=True)
        last_t, last_b = t, b
threading.Thread(target=report, daemon=True).start()
with ThreadPoolExecutor(workers) as ex:
    list(ex.map(fetch, range(n)))
stop.set()

h = hashlib.sha256()
with open(out, "wb") as f:
    for i in range(n):
        b = open(os.path.join(parts, f"{i:05d}"), "rb").read()
        h.update(b)
        f.write(b)
ok = h.hexdigest() == want
print("SHA256", "OK" if ok else f"MISMATCH {h.hexdigest()}", flush=True)
sys.exit(0 if ok else 1)
