"""Thermal governor for renders on the user's Dell G3 (it BSODed and thermal-shut-down on 2026-12-02 during one render).

Between frames:
  * pace: sleep PACE x (time the frame took), so the machine is never at 100 % duty;
  * every CHECK seconds read the GPU temperature (nvidia-smi). At >= HOT degC pause, and resume only at <= RESUME degC (hysteresis),
    polling every 5 s. CPU and GPU share heat pipes in this laptop, so the GPU reading is the chassis-heat signal
    (CPU / NVMe sensors need admin rights and are not readable here).
  * if nvidia-smi cannot be read 3 times in a row: fall back to a heavy pace (1.5x) so a blind render still runs cool.
Environment overrides: TT_HOT, TT_RESUME, TT_PACE."""
import os, subprocess, time

SMI = "C:/Windows/System32/nvidia-smi.exe"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def gpu_temp():
    try:
        r = subprocess.run([SMI, "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=8, creationflags=NOWIN)
        return int(r.stdout.strip().splitlines()[0])
    except Exception:
        return None


def vram_mb():
    """GPU memory in use (MiB, whole GPU) - logged per frame to see whether driver resets follow VRAM pressure"""
    try:
        r = subprocess.run([SMI, "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=8, creationflags=NOWIN)
        return int(r.stdout.strip().splitlines()[0])
    except Exception:
        return None


def mem_gb():
    """this process's working set and peak working set in GB (Windows), for memory logging"""
    import ctypes
    import ctypes.wintypes as wt

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t)]
    try:
        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        k32, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
        k32.GetCurrentProcess.restype = wt.HANDLE                     # a 64-bit pseudo-handle: don't let ctypes cut it to int
        psapi.GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(PMC), wt.DWORD]
        psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
        return round(pmc.WorkingSetSize / 2 ** 30, 2), round(pmc.PeakWorkingSetSize / 2 ** 30, 2)
    except Exception:
        return None, None


class Governor:
    def __init__(self, hot=None, resume=None, pace=None, check=2.0, log=print, stop_file=None):
        self.hot = float(os.environ.get("TT_HOT", hot or 70))
        self.resume = float(os.environ.get("TT_RESUME", resume or 62))
        self.pace = float(os.environ.get("TT_PACE", pace if pace is not None else 0.5))
        self.check, self.log, self.stop_file = check, log, stop_file
        self.last_check = 0.0
        self.fails = 0
        self.tmax = 0
        self.paused_s = 0.0
        self.pauses = 0
        self.last = None

    def stopped(self):
        return bool(self.stop_file) and os.path.exists(self.stop_file)

    def cool_down(self, target=None, plateau_s=45.0, max_s=300.0):
        """Sleep until the GPU is <= target (default: resume).  A laptop GPU can idle ABOVE the target (59 C here, 0 % load), so
        the wait also ends once the temperature is <= hot - 3 and has not dropped for plateau_s, or max_s have passed at that
        level.  Above hot - 3 it keeps waiting.  A STOP file ends the wait.  Returns (last reading, seconds waited)."""
        target = self.resume if target is None else target
        ceiling = self.hot - 3
        t0 = time.time()
        t = gpu_temp()
        best, best_at = t, t0
        while t is not None and t > target and not self.stopped():
            now = time.time()
            if t <= ceiling and (now - best_at >= plateau_s or now - t0 >= max_s):
                break
            time.sleep(5)
            t = gpu_temp()
            if t is not None and (best is None or t < best):
                best, best_at = t, time.time()
        return t, time.time() - t0

    def after_frame(self, frame_s):
        pace = self.pace if self.fails < 3 else max(self.pace, 1.5)
        if pace > 0 and frame_s > 0:
            time.sleep(min(10.0, pace * frame_s))
        now = time.time()
        if now - self.last_check < self.check:
            return
        self.last_check = now
        t = gpu_temp()
        if t is None:
            self.fails += 1
            if self.fails == 3:
                self.log("thermal: nvidia-smi unreadable 3x -> blind mode, pace 1.5x")
            return
        self.fails = 0
        self.last = t
        self.tmax = max(self.tmax, t)
        if t >= self.hot:
            self.pauses += 1
            t0 = time.time()
            self.log(f"thermal: GPU {t} C >= {self.hot:.0f} -> pausing until <= {self.resume:.0f} C")
            t, _ = self.cool_down(self.resume, plateau_s=60.0, max_s=600.0)
            dt = time.time() - t0
            self.paused_s += dt
            self.log(f"thermal: GPU {t} C, resumed after {dt:.0f} s")

    def summary(self):
        return f"GPU max {self.tmax} C, last {self.last} C, {self.pauses} pauses, {self.paused_s:.0f} s paused, pace {self.pace}x"
