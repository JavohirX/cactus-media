<#
  Unattended driver for the claymation render. Start it DETACHED (Start-Process) so it survives the chat session:
    Start-Process powershell.exe -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','D:/source/pov-ray/blender_spike/render_clay_driver.ps1' -WindowStyle Hidden
  What it does: renders the 720 poses (frames 1,3,..,1439) at 1280x720 through safe_run.ps1 (BelowNormal, 6 of 12 cores, RAM guard), ten key frames
  (one per shot) first so problems show up early; if Blender is stopped by the RAM watchdog or crashes, it waits and restarts (frames on disk are kept);
  at the end it encodes the MP4 (24 fps, every pose held for 2 frames) and a contact sheet.
  Clean pause:  create an empty file  blender_spike/out_clay/STOP   (the render finishes its current frame and the driver stops).
  Progress:     blender_spike/out_clay/driver.log  and  render_<n>.txt
#>
param(
  [double]$Throttle = 0.3,
  [string]$Res = '1280x720',
  [string]$Out = 'D:/source/pov-ray/blender_spike/out_clay',
  [int]$MaxTries = 12,
  [int]$Cores = 6,
  [string]$Priority = 'BelowNormal',
  [int]$Samples = 32
)
$ErrorActionPreference = 'Continue'
$root = 'D:/source/pov-ray'
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$log = "$Out/driver.log"
function Log($m) { ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) | Add-Content -Path $log }
function Count-Poses { (Get-ChildItem $Out -Filter 'b*.png' -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 1000 }).Count }

$env:STYLE = 'clay'; $env:HOLD = '2'; $env:SKIP_EXISTING = '1'; $env:THROTTLE = "$Throttle"; $env:CLAY_SAMPLES = "$Samples"
$env:SCENE_MODULES = 'mod_props,mod_plant,mod_sol,mod_fx'
$probes = '61,201,331,421,551,701,881,1001,1201,1381'   # one pose per shot, rendered first
$frames = "$probes,1-1439:2"
$noProgress = 0
Log "driver start: res=$Res throttle=$Throttle cores=$Cores priority=$Priority samples=$Samples out=$Out poses on disk: $(Count-Poses)"

for ($try = 1; $try -le $MaxTries; $try++) {
  if (Test-Path "$Out/STOP") { Log 'STOP file found: pausing'; exit 0 }
  $before = Count-Poses
  if ($before -ge 720) { break }
  $blArgs = "-b --factory-startup -noaudio --python-exit-code 1 -t $Cores -P $root/blender_spike/scene.py -- --frames $frames --res $Res --outdir $Out"
  Log "try ${try}: starting Blender ($before/720 poses on disk)"
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$root/blender_spike/safe_run.ps1" -Exe "$root/blender_spike/blender/blender.exe" `
      -Arguments $blArgs -Log "$Out/render_$try.txt" -Cores $Cores -Priority $Priority -MinFreeStartGB 2.5 -MinFreeKillGB 1.0 | Add-Content -Path $log
  $code = $LASTEXITCODE
  $after = Count-Poses
  Log "try $try ended: exit $code, poses $before -> $after"
  if (Test-Path "$Out/STOP") { Log 'STOP file found: pausing'; exit 0 }
  if ($after -ge 720) { break }
  if ($after -le $before) { $noProgress++ } else { $noProgress = 0 }
  if ($noProgress -ge 3) { Log 'FAILED: three tries without progress, giving up (see render_*.txt)'; exit 1 }
  if ($code -eq 2 -or $code -eq 3) { Log 'waiting 90 s (RAM / busy)'; Start-Sleep -Seconds 90 } else { Start-Sleep -Seconds 20 }
}

$n = Count-Poses
Log "render phase finished: $n/720 poses"
if ($n -ge 700) {
  Log 'encoding'
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$root/blender_spike/safe_run.ps1" -Exe 'python' `
      -Arguments "-I $root/blender_spike/encode_clay.py $Out $root/blender_spike/not_yet_clay.mp4 24" -Log "$Out/encode.txt" -Cores 6 -MinFreeStartGB 1.5 | Add-Content -Path $log
  Log "encode exit $LASTEXITCODE; done"
} else {
  Log 'not enough poses to encode; rerun the driver to continue'
}
