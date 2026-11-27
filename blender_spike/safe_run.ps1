<#
  Safe launcher for every heavy process (Blender, POV-Ray, ffmpeg). Written after a render froze the user's laptop on 2026-11-27.
  It enforces what good intentions did not:
    * refuses to start if another Blender / POV-Ray / ffmpeg process is already running (one heavy job at a time)
    * refuses to start if free RAM is below -MinFreeStartGB (default 3.0 GB)
    * runs the process at BelowNormal priority, pinned to the LAST -Cores logical processors (default 6 of 12), so the desktop always has cores
    * watchdog: kills the process if free RAM falls below -MinFreeKillGB (default 0.9 GB) -> exit code 3 (renders are resumable: SKIP_EXISTING)
  Exit codes: 0/child code = finished, 2 = refused to start, 3 = stopped by the watchdog.
  Environment variables of the caller (STYLE, SCENE_MODULES, ...) are inherited by the child.
  Example:  pwsh -NoProfile -File blender_spike/safe_run.ps1 -Exe D:/.../blender.exe -Arguments "-b -P scene.py -- --frames 310" -Log out.txt
#>
param(
  [Parameter(Mandatory = $true)][string]$Exe,
  [string]$Arguments = "",
  [string]$Log = "",
  [int]$Cores = 6,
  [string]$Priority = 'BelowNormal',
  [double]$MinFreeStartGB = 3.0,
  [double]$MinFreeKillGB = 0.9,
  [int]$PollSeconds = 3
)
$ErrorActionPreference = 'Stop'

function Get-FreeGB { (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB }   # FreePhysicalMemory is in KB

$busy = Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^(blender|povray|ffmpeg)' }
if ($busy) {
  Write-Host ("REFUSED: another heavy process is running: " + (($busy | ForEach-Object { $_.ProcessName + ':' + $_.Id }) -join ', '))
  exit 2
}
$free = Get-FreeGB
if ($free -lt $MinFreeStartGB) {
  Write-Host ("REFUSED: only {0:N1} GB RAM free (need {1:N1} GB). Close something or try again later." -f $free, $MinFreeStartGB)
  exit 2
}

$sp = @{ FilePath = $Exe; PassThru = $true; WindowStyle = 'Hidden' }
if ($Arguments) { $sp.ArgumentList = $Arguments }
if ($Log) { $sp.RedirectStandardOutput = $Log; $sp.RedirectStandardError = "$Log.err" }
$p = Start-Process @sp
$null = $p.Handle   # keeps the handle open so ExitCode is reliable in Windows PowerShell 5.1
try { $p.PriorityClass = $Priority } catch { Write-Host "could not set priority: $_" }
try {
  $n = [Environment]::ProcessorCount
  $mask = ((1 -shl $Cores) - 1) -shl ($n - $Cores)
  $p.ProcessorAffinity = [IntPtr]$mask
} catch { Write-Host "could not set affinity: $_" }
Write-Host ("started pid {0}, {4}, last {1} of {2} logical cores, free RAM {3:N1} GB" -f $p.Id, $Cores, [Environment]::ProcessorCount, $free, $Priority)

while (-not $p.HasExited) {
  Start-Sleep -Seconds $PollSeconds
  $free = Get-FreeGB
  if ($free -lt $MinFreeKillGB) {
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^(blender|povray)' } | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Host ("STOPPED by watchdog: free RAM fell to {0:N2} GB" -f $free)
    exit 3
  }
}
$p.WaitForExit()
exit $p.ExitCode
