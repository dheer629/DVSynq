# Real double-click style launch of the windowed DVSynq.exe on Windows:
# the process must stay up, write runtime.json, answer /api/brand and show a "DVSynq AI" window.
param([string]$Exe = "dist\DVSynq\DVSynq.exe", [string]$Label = "portable", [string]$Out = "gui_check", [switch]$KeepRuntime, [switch]$AllowFallback)
$ErrorActionPreference = "Continue"
New-Item -ItemType Directory -Force $Out | Out-Null
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Shot($name) {
  try {
    $b = [System.Windows.Forms.SystemInformation]::VirtualScreen
    $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
    $g = [System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Left, $b.Top, 0, 0, $bmp.Size)
    $bmp.Save("$Out\$Label-$name.png"); $g.Dispose(); $bmp.Dispose()
  } catch { Write-Host "screenshot failed: $_" }
}
function Windows() {
  Get-Process | Where-Object { $_.MainWindowTitle } | ForEach-Object { "$($_.ProcessName) [$($_.Id)]: $($_.MainWindowTitle)" }
}
$rt = Join-Path $env:APPDATA "DVSynq\runtime.json"
if (-not $KeepRuntime) { Remove-Item $rt -ErrorAction SilentlyContinue }
$before = if (Test-Path $rt) { (Get-Content $rt -Raw | ConvertFrom-Json).pid } else { 0 }
$exePath = (Resolve-Path $Exe).Path
Write-Host "== launching $exePath ($Label)"
$p = Start-Process -FilePath $exePath -PassThru -WorkingDirectory (Split-Path $exePath)
$ok = $false; $why = "runtime.json never appeared"
for ($i = 0; $i -lt 180; $i++) {
  Start-Sleep 1
  $alive = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
  # started from a console (like here), DVSynq.exe hands the window to a detached copy and returns 0 at once
  if (-not $alive -and $p.ExitCode -ne 0) { $why = "process exited early with code $($p.ExitCode) after $i s"; break }
  if (-not $alive -and -not (Get-Process -Name DVSynq -ErrorAction SilentlyContinue) -and $i -gt 20) { $why = "no DVSynq process left after $i s"; break }
  if (Test-Path $rt) {
    try {
      $d = Get-Content $rt -Raw | ConvertFrom-Json
      if ($before -and $d.pid -eq $before) { throw "still the old copy's runtime.json" }
      $brand = Invoke-RestMethod -Uri "http://127.0.0.1:$($d.port)/api/brand" -Headers @{ "X-DT-Token" = $d.token } -TimeoutSec 10
      Write-Host "server up after $i s: $($brand.product) $($brand.version)"
      $ok = $true; break
    } catch { $why = "server not answering: $_" }
  }
}
$win = $false
if ($ok) {
  for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep 1
    $w = Windows | Where-Object { $_ -match "DVSynq AI" }
    if ($w) { Write-Host "window: $w"; $win = $true; break }
  }
  if (-not $win) { $why = "server is up but no 'DVSynq AI' window appeared" }
  # a window title alone is not enough: the page inside must have loaded and connected to the app
  $page = $false
  if ($win) {
    for ($i = 0; $i -lt 60; $i++) {
      try {
        $f = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$($d.port)/api/focus" -Headers @{ "X-DT-Token" = $d.token } -ContentType "application/json" -Body "{}" -TimeoutSec 5
        if ($f.window) { Write-Host "page loaded and connected after $i s"; $page = $true; break }
      } catch { }
      $log = Get-Content "$env:APPDATA\DVSynq\logs\startup.log" -Raw -ErrorAction SilentlyContinue
      if ($AllowFallback -and $log -match "pid $($d.pid) NO WINDOW") { Write-Host "watchdog fired: no WebView2 page - fallback offered"; $page = $true; break }
      Start-Sleep 1
    }
    if ($page -and -not $AllowFallback) {      # the app's own "screenshot of the window" must return a real picture
      try {
        $shot = "$Out\$Label-own-window.png"
        Start-Sleep 3
        Invoke-WebRequest -Method Post -Uri "http://127.0.0.1:$($d.port)/api/screenshot/window" -Headers @{ "X-DT-Token" = $d.token } -OutFile $shot -TimeoutSec 20 -UseBasicParsing
        $img = [System.Drawing.Image]::FromFile((Resolve-Path $shot).Path); $size = "$($img.Width)x$($img.Height)"; $wide = $img.Width; $img.Dispose()
        $kb = [int]((Get-Item $shot).Length / 1KB)
        Write-Host "own window screenshot: $size, $kb KB"
        if ($wide -lt 600 -or $kb -lt 8) { throw "picture too small or blank" }
      } catch { $page = $false; $win = $false; $why = "screenshot of the own window failed: $_"; Write-Host $why }
    }
    if (-not $page -and $win) { $win = $false; $why = "a window opened but the page never loaded (blank WebView2)" }
  }
  Start-Sleep 6
}
Shot "after-launch"
Write-Host "== top-level windows"; Windows | ForEach-Object { Write-Host "  $_" }
Write-Host "== processes"; Get-Process | Where-Object { $_.ProcessName -match "DVSynq|msedgewebview2" } | Format-Table Id, ProcessName, StartTime -AutoSize | Out-String | Write-Host
foreach ($f in @("$env:APPDATA\DVSynq\logs\startup.log", "$env:TEMP\dvsynq_console.log", "$env:APPDATA\DVSynq\logs\startup_error.log", "$env:TEMP\startup_error.log")) {
  if (Test-Path $f) { Write-Host "== $f"; Get-Content $f -Tail 80 | Write-Host; Copy-Item $f "$Out\$Label-$(Split-Path $f -Leaf)" }
}
Get-Process | Where-Object { $_.ProcessName -match "^DVSynq" } | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep 3
if ($ok -and $win) { Write-Host "GUI LAUNCH OK ($Label)"; exit 0 }
Write-Host "GUI LAUNCH FAILED ($Label): $why"; exit 1
