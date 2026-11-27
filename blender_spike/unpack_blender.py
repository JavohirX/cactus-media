"""Unpack the verified Blender zip to blender_spike/blender/ (flat: blender/blender.exe) and print its version.
usage: python blender_spike/unpack_blender.py   (run after pdl.py printed SHA256 OK)
"""
import os, shutil, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ZIP = os.path.join(HERE, "_dl", "blender-4.5.17-windows-x64.zip")
TMP = os.path.join(HERE, "_unpack_tmp")
DST = os.path.join(HERE, "blender")

if os.path.exists(os.path.join(DST, "blender.exe")):
    sys.exit("already unpacked: " + DST)
shutil.rmtree(TMP, ignore_errors=True)
with zipfile.ZipFile(ZIP) as z:
    bad = z.testzip()
    if bad:
        sys.exit("corrupt member: " + bad)
    z.extractall(TMP)
(top,) = os.listdir(TMP)
shutil.rmtree(DST, ignore_errors=True)
os.rename(os.path.join(TMP, top), DST)
shutil.rmtree(TMP, ignore_errors=True)
exe = os.path.join(DST, "blender.exe")
print("unpacked to", DST)
print(subprocess.run([exe, "--version"], capture_output=True, text=True).stdout.strip())
