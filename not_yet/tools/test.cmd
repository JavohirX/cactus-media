@echo off
C:\cygwin64\bin\bash.exe -lc "bash /cygdrive/d/source/pov-ray/not_yet/test_frames.sh" || exit /b 1
python "%~dp0..\contact.py"
