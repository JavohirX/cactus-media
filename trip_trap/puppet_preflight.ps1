# Pre-flight for puppet_render.sh (the puppet maker's render door). Exit 0 = go; 2 = refused (the reason is printed).
# Rules (memory feedback-dont-overload-the-pc): one heavy job at a time; never start after a crash (System 41/86/88/1001) without
# the user's word; a GPU driver reset (nvlddmkm 153) = back off and continue, but two in 30 minutes = stop and report;
# start on a cool GPU; enough free RAM to start (4 GB for a turnaround, 6 GB for in-set stills, as the Producer's pre-flight).
# safe_run.ps1 then watches RAM during the job (its thresholds are never lowered here).
param([int]$CrashHours = 6, [int]$TdrMinutes = 30, [int]$HotC = 68, [int]$WaitS = 180, [double]$MinGB = 4)

$busy = @(Get-Process blender, povray, pvengine, ffmpeg -ErrorAction SilentlyContinue)
if ($busy.Count -gt 0) {
  Write-Output ("REFUSED: another heavy job is running: " + (($busy | ForEach-Object { "$($_.ProcessName):$($_.Id)" }) -join ", ") + ". One at a time: wait and retry.")
  exit 2
}
$crash = @(Get-WinEvent -FilterHashtable @{LogName = 'System'; Id = 41, 86, 88, 1001; StartTime = (Get-Date).AddHours(-$CrashHours)} -ErrorAction SilentlyContinue)
if ($crash.Count -gt 0 -and $env:PUPPET_CRASH_ACK -ne "user-said-go") {
  Write-Output ("REFUSED: crash/thermal events in the last $CrashHours h (" + (($crash | ForEach-Object { "$($_.Id)@$($_.TimeCreated.ToString('HH:mm'))" }) -join ", ") + "). Only the user can say go; report to the Producer.")
  exit 2
}
$tdr = @(Get-WinEvent -FilterHashtable @{LogName = 'System'; Id = 153; StartTime = (Get-Date).AddMinutes(-$TdrMinutes)} -ErrorAction SilentlyContinue)
if ($tdr.Count -ge 2) {
  Write-Output "REFUSED: $($tdr.Count) GPU driver resets in the last $TdrMinutes min. Stop rendering and report to the Producer."
  exit 2
}
$t0 = Get-Date
while ($true) {
  $temp = $null
  try { $temp = [int](& nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader 2>$null | Select-Object -First 1) } catch {}
  if ($null -eq $temp -or $temp -lt $HotC) { break }
  if (((Get-Date) - $t0).TotalSeconds -gt $WaitS) { Write-Output "REFUSED: GPU still at $temp C after $WaitS s. Retry later."; exit 2 }
  Start-Sleep -Seconds 10
}
$mem = [math]::Round((Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory).AvailableMBytes / 1024, 1)
if ($mem -lt $MinGB) {
  Write-Output "REFUSED: $mem GB RAM available, this job needs $MinGB GB to start. Close programs (or wait) and retry; report if it stays low."
  exit 2
}
Write-Output "preflight ok: GPU $temp C, $mem GB available, $($tdr.Count) driver reset(s) in the last $TdrMinutes min"
exit 0
