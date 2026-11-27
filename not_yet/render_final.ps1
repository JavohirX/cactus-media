# NOT YET - the whole final pipeline, resumable. Run it detached so it survives the shell that started it:
#   Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','D:\source\pov-ray\not_yet\render_final.ps1' -WindowStyle Hidden
# Steps: colour pass (all 1440 frames) -> depth pass (only frames with depth of field) -> compositing -> mp4.
# Every pass runs as two halves at the same time (one half parses the scene while the other traces).
# Each step resumes where the last run stopped. Progress: render_final.log. Below-normal priority.
$ErrorActionPreference = 'Stop'
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
Set-Location $PSScriptRoot
$log = Join-Path $PSScriptRoot 'render_final.log'
function Log($m) { ('[{0}] {1}' -f (Get-Date -Format 'HH:mm:ss'), $m) | Tee-Object -FilePath $log -Append }
function CygPar([string[]]$cmds) {
    $procs = @(); $i = 0
    foreach ($c in $cmds) {
        $i++
        $p = Start-Process -FilePath 'C:\cygwin64\bin\bash.exe' -NoNewWindow -PassThru `
            -RedirectStandardOutput (Join-Path $PSScriptRoot "render_out_$i.txt") -RedirectStandardError (Join-Path $PSScriptRoot "render_err_$i.txt") `
            -ArgumentList '-lc', "`"cd /cygdrive/d/source/pov-ray/not_yet && $c`""
        $null = $p.Handle          # cache the handle so the process state stays readable (Windows PowerShell 5.1)
        $procs += $p
    }
    foreach ($p in $procs) { $p.WaitForExit() }
    for ($k = 1; $k -le $cmds.Count; $k++) {        # judge by what render_range.sh printed, not by the exit code
        $out = [string](Get-Content (Join-Path $PSScriptRoot "render_out_$k.txt") -Raw)
        if ($out -match 'FAILED' -or $out -notmatch 'pass done|up to date') { throw "failed: $($cmds[$k - 1])`n$out" }
    }
}
try {
Log 'pipeline start'
CygPar @('bash render_range.sh color 1 720', 'bash render_range.sh color 721 1440')
Log 'colour pass finished'
foreach ($r in (python tools/depth_ranges.py)) {
    $a, $b = [int[]]($r -split ' ')
    $m = [int][math]::Floor(($a + $b) / 2)
    CygPar @("bash render_range.sh depth $a $m", "bash render_range.sh depth $($m + 1) $b")
}
Log 'depth pass finished; compositing'
python post.py 1 1440 --jobs 6 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { throw 'post.py failed' }
$n = (Get-ChildItem frames_final -Filter 'f*.png').Count
if ($n -ne 1440) { throw "expected 1440 final frames, found $n" }
Log 'encoding'
ffmpeg -y -loglevel error -framerate 24 -i frames_final\f%04d.png -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -movflags +faststart ..\not_yet.mp4 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { throw 'ffmpeg failed' }
Log ('DONE ..\not_yet.mp4  ' + (ffprobe -v error -show_entries format=duration -of csv=p=0 ..\not_yet.mp4))
} catch { Log ('ERROR: ' + $_.Exception.Message); throw }
