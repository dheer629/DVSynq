<#  Checks the DVSynq that is installed on this PC. Run Validate.cmd, or:  powershell -ExecutionPolicy Bypass -File validate.ps1

    It works in a folder of its own. Your sessions, settings and passwords are read by nobody and changed by nothing; no session is opened
    and nothing is sent to the network. The report goes to the folder of this file, or to -Out.                                            #>
param([string]$Exe = "", [string]$Out = "")
$ErrorActionPreference = "Stop"
$rows = New-Object System.Collections.ArrayList
function Test-It([string]$Area, [string]$Name, [scriptblock]$Do) {
  $t = Get-Date
  try { $said = [string](& $Do); $state = "PASS" }
  catch [System.NotSupportedException] { $said = $_.Exception.Message; $state = "SKIP" }
  catch { $said = $_.Exception.Message; $state = "FAIL" }
  $s = [math]::Round(((Get-Date) - $t).TotalSeconds, 1)
  [void]$rows.Add([pscustomobject]@{ Area = $Area; Check = $Name; Result = $state; Detail = $said; Seconds = $s })
  Write-Host ("  {0}  {1}: {2}" -f $state, $Name, $said) -ForegroundColor $(if ($state -eq "PASS") { "Green" } elseif ($state -eq "SKIP") { "Yellow" } else { "Red" })
}
function Skip([string]$why) { throw [System.NotSupportedException]$why }
function Need($ok, [string]$why) { if (-not $ok) { throw $why } }
if (-not $Out) { $Out = Split-Path -Parent $MyInvocation.MyCommand.Path }
if (-not $Exe) {
  $Exe = @("$env:LOCALAPPDATA\Programs\DVSynq AI\DVSynq.exe", "$env:ProgramFiles\DVSynq AI\DVSynq.exe", "${env:ProgramFiles(x86)}\DVSynq AI\DVSynq.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
  if (-not $Exe) {
    $k = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*", "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*" -ErrorAction SilentlyContinue |
      Where-Object { $_.PSObject.Properties["DisplayName"] -and $_.DisplayName -like "DVSynq*" } | Select-Object -First 1
    if ($k) { $Exe = Join-Path $k.InstallLocation "DVSynq.exe" }
  }
}
if (-not $Exe -or -not (Test-Path $Exe)) { Write-Host "DVSynq is not installed here. Install it first, or: validate.ps1 -Exe C:\path\DVSynq.exe" -ForegroundColor Red; exit 2 }
$Exe = (Resolve-Path $Exe).Path
$work = Join-Path ([IO.Path]::GetTempPath()) ("dvsynq_check_" + [guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory $work | Out-Null
$mine = Join-Path $env:APPDATA "DVSynq"
$before = if (Test-Path "$mine\sessions.json") { (Get-FileHash "$mine\sessions.json").Hash } else { "" }
Write-Host "Checking $Exe`n"

Test-It "Installation" "version of the program" { $v = (Get-Item $Exe).VersionInfo.ProductVersion; Need $v "no version"; $script:ver = $v.Trim(); $v }
Test-It "Installation" "signature" { $s = Get-AuthenticodeSignature $Exe; if ($s.Status -eq "NotSigned") { Skip "not signed: Windows may ask once before it starts" }; Need ($s.Status -eq "Valid") "signature: $($s.Status)"; $s.SignerCertificate.Subject }
Test-It "Installation" "WebView2, which shows the window" {
  $v = foreach ($r in "HKLM:\SOFTWARE\WOW6432Node", "HKLM:\SOFTWARE", "HKCU:\Software") { (Get-ItemProperty "$r\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" -ErrorAction SilentlyContinue).pv }
  $v = $v | Where-Object { $_ -and $_ -ne "0.0.0.0" } | Select-Object -First 1; Need $v "not found: the window opens in Edge or Chrome instead"; $v }
Test-It "Installation" "the folder of your settings can be written" { New-Item -ItemType Directory -Force $mine | Out-Null; $f = "$mine\.check_$PID"; "x" | Set-Content $f; Remove-Item $f; $mine }

Test-It "Program" "self test: modules, encryption, SSH, commands, files, tunnel" {
  $f = Join-Path ([IO.Path]::GetTempPath()) "dvsynq_selftest.txt"; Remove-Item $f -ErrorAction SilentlyContinue
  $p = Start-Process $Exe "--selftest" -PassThru -WindowStyle Hidden
  Need ($p.WaitForExit(180000)) "no end after 3 minutes"
  Need (Test-Path $f) "no result"; $t = Get-Content $f
  $bad = $t | Where-Object { $_ -like "*FAIL*" }; Need (-not $bad) ($bad -join "; "); $t[-1] }

$data = Join-Path $work "data"; $port = 20000 + (Get-Random -Maximum 20000); $d = $null
Test-It "Program" "starts with an empty folder" {
  $script:proc = Start-Process $Exe "--headless --port $port --data-dir `"$data`"" -PassThru -WindowStyle Hidden
  for ($i = 0; $i -lt 90; $i++) { Start-Sleep 1; if (Test-Path "$data\runtime.json") { try { $script:d = Get-Content "$data\runtime.json" -Raw | ConvertFrom-Json; break } catch { } } }
  Need $script:d "it did not answer after 90 s"; "after $i s, $($script:d.version)" }
function Api([string]$Path, $Body = $null) {
  Need $script:d "the program is not running"
  $a = @{ Uri = "http://127.0.0.1:$($script:d.port)$Path"; Headers = @{ "X-DT-Token" = $script:d.token }; TimeoutSec = 60; UseBasicParsing = $true }
  if ($null -ne $Body) { $a.Method = "Post"; $a.ContentType = "application/json; charset=utf-8"; $a.Body = [Text.Encoding]::UTF8.GetBytes((ConvertTo-Json $Body -Depth 9 -Compress)) }
  Invoke-RestMethod @a }
function Type-In($Tab, [string]$Text) {                    # the way the window does it
  $w = New-Object Net.WebSockets.ClientWebSocket; $w.Options.SetRequestHeader("X-DT-Token", $script:d.token); $no = [Threading.CancellationToken]::None
  $w.ConnectAsync([uri]"ws://127.0.0.1:$($script:d.port)/ws", $no).Wait(10000) | Out-Null
  $m = [Text.Encoding]::UTF8.GetBytes((ConvertTo-Json @{ t = "in"; tab = $Tab.id; connection = $Tab.connection_id; d = $Text } -Compress))
  $w.SendAsync([ArraySegment[byte]]::new($m), "Text", $true, $no).Wait(10000) | Out-Null; Start-Sleep 1; $w.Dispose() }
function Output([string]$Tab, [string]$Want) {
  for ($i = 0; $i -lt 40; $i++) { Start-Sleep -Milliseconds 500; $t = [string](Api "/api/tabs/$Tab/scrollback"); if ($t -match $Want) { return $true } }; return $false }
Test-It "Program" "only the window may talk to it" { try { Invoke-RestMethod "http://127.0.0.1:$port/api/state" -TimeoutSec 10 -UseBasicParsing | Out-Null; $ok = $false } catch { $ok = $_.Exception.Message -match "403" }; Need $ok "it answers without the token"; "refused without the token" }
foreach ($sh in "cmd.exe", "powershell.exe") {
  Test-It "Terminal" "$sh runs a command" {
    $r = Api "/api/tabs/open" @{ session = @{ name = $sh; protocol = "local"; shell = $sh }; cols = 120; rows = 30 }
    Start-Sleep 3
    Type-In $r $(if ($sh -like "cmd*") { "echo CHECK_%OS%`r" } else { "echo CHECK_`$env:OS`r" })
    Need (Output $r.id "CHECK_Windows_NT") "no output"; Api "/api/tabs/$($r.id)/action" @{ action = "close" } | Out-Null; "answers" }.GetNewClosure() }
Test-It "Import" "PuTTY sessions in the registry of this PC" {
  $k = "HKCU:\Software\SimonTatham\PuTTY\Sessions"; if (-not (Test-Path $k)) { Skip "no PuTTY sessions on this PC" }
  $n = @(Get-ChildItem $k | Where-Object { $_.PSChildName -ne "Default%20Settings" }).Count
  $r = Api "/api/import" @{ source = "putty_registry" }; "$($r.added) of $n taken over into the folder of this check, $($r.tunnels) tunnels" }
Test-It "Import" "SuperPuTTY sessions of this PC" {
  $f = Get-ChildItem "$([Environment]::GetFolderPath('MyDocuments'))\SuperPuTTY\Sessions.XML", "$env:APPDATA\SuperPuTTY\Sessions.XML" -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $f) { Skip "no SuperPuTTY on this PC" }
  [xml]$x = Get-Content $f.FullName -Raw; $n = @($x.ArrayOfSessionData.SessionData).Count
  $r = Api "/api/import" @{ source = "file"; path = $f.FullName }; Need ($r.found -eq $n) "$($r.found) of $n were read"; "$n sessions, $($r.tunnels) tunnels" }
Test-It "Data" "a password is encrypted by Windows, and read again" {
  $s = Api "/api/sessions" @{ name = "check"; host = "192.0.2.1"; username = "x"; save_password = $true; password = "Check-9-Secret" }
  $raw = Get-ChildItem $data -Recurse -File | Where-Object { $_.Length -lt 5MB } | Where-Object { (Get-Content $_.FullName -Raw -ErrorAction SilentlyContinue) -match "Check-9-Secret" }
  Need (-not $raw) "readable in $($raw.Name)"; $st = Api "/api/state"; Need (@($st.sessions.sessions | Where-Object { $_.id -eq $s.id })[0].has_password) "lost"; "not readable in any file" }
Test-It "Data" "backup of the configuration" { $r = Api "/api/config/export" @{ sections = @("sessions", "settings"); passphrase = "" }; Need (Test-Path $r.path) "no file"; Remove-Item $r.path; "$($r.counts.sessions) sessions in one file" }
Test-It "This PC" "serial ports" { $p = [IO.Ports.SerialPort]::GetPortNames(); if (-not $p) { Skip "no serial port. Connect the adapter and run this again" }; $st = Api "/api/state"; $have = ($st.serial_ports | ConvertTo-Json); foreach ($x in $p) { Need ($have -match $x) "$x is missing in DVSynq" }; $p -join ", " }
if ($script:proc -and -not $script:proc.HasExited) { Stop-Process -Id $script:proc.Id -Force -ErrorAction SilentlyContinue }
Start-Sleep 1
Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
Test-It "Your data" "your own sessions were not touched" { $now = if (Test-Path "$mine\sessions.json") { (Get-FileHash "$mine\sessions.json").Hash } else { "" }; Need ($now -eq $before) "sessions.json changed (is DVSynq open beside this check?)"; if ($before) { "same file as before" } else { "no sessions yet" } }

$bad = @($rows | Where-Object Result -eq "FAIL"); $skip = @($rows | Where-Object Result -eq "SKIP")
$sum = "$(@($rows | Where-Object Result -eq 'PASS').Count) passed, $($bad.Count) failed, $($skip.Count) skipped"
$enc = { param($x) [System.Security.SecurityElement]::Escape([string]$x) }
$body = ($rows | ForEach-Object { "<tr class='$($_.Result)'><td>$($_.Result)</td><td>$(& $enc $_.Area)</td><td>$(& $enc $_.Check)</td><td>$(& $enc $_.Detail)</td><td>$($_.Seconds) s</td></tr>" }) -join "`n"
$file = Join-Path $Out "DVSynq-check.html"
@"
<!doctype html><meta charset="utf-8"><title>DVSynq check</title><style>body{font:15px Segoe UI,sans-serif;max-width:1000px;margin:2rem auto;padding:0 16px;color-scheme:light dark}table{border-collapse:collapse;width:100%}td{border-bottom:1px solid #8885;padding:6px}.PASS td:first-child{color:#1a8f4a}.FAIL td:first-child{color:#d0342c}.SKIP td:first-child{color:#b07800}</style>
<h1>DVSynq $script:ver on this PC</h1><p><b>$sum</b> &middot; $(Get-Date -Format 'yyyy-MM-dd HH:mm') &middot; $([Environment]::OSVersion.VersionString)</p><table>$body</table><p>What no program can check for you is in Checklist.csv.</p>
"@ | Set-Content $file -Encoding UTF8
Write-Host "`nVALIDATE: $sum`nReport: $file"
exit $(if ($bad.Count) { 1 } else { 0 })
