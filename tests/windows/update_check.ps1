# A real update: the published version is installed, used and still open. The new installer goes over it. Sessions, settings and passwords must be there.
param([string]$Setup, [string]$Old)
$ErrorActionPreference = "Stop"
$data = Join-Path $env:APPDATA "DVSynq"; $quiet = "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"; $bad = 0
function Ok($what, $good) { if ($good) { Write-Host "   + $what" } else { Write-Host "   X $what"; $script:bad++ } }
function Exe() { Get-ChildItem "$env:LOCALAPPDATA\Programs" -Recurse -Filter DVSynq.exe | Select-Object -First 1 -ExpandProperty FullName }
function Api($d, $path, $body) {
  $a = @{ Uri = "http://127.0.0.1:$($d.port)$path"; Headers = @{ "X-DT-Token" = $d.token }; TimeoutSec = 20 }
  if ($body) { $a.Method = "Post"; $a.ContentType = "application/json"; $a.Body = ($body | ConvertTo-Json -Depth 6) }
  Invoke-RestMethod @a
}
function Runtime() { Get-Content "$data\runtime.json" -Raw | ConvertFrom-Json }

Get-Process DVSynq -ErrorAction SilentlyContinue | Stop-Process -Force
$un = Get-ChildItem "$env:LOCALAPPDATA\Programs" -Recurse -Filter unins000.exe | Select-Object -First 1
if ($un) { Start-Process $un.FullName -ArgumentList $quiet -Wait; Start-Sleep 3 }
if (Test-Path $data) { Rename-Item $data "DVSynq-before-update" }

Start-Process $Old -ArgumentList $quiet -Wait
./tests/windows/gui_launch.ps1 -Exe (Exe) -Label 8a-published
if ($LASTEXITCODE) { Write-Host "the published version did not start"; exit 1 }
$proc = Start-Process (Exe) -PassThru; $d = $null
for ($i = 0; $i -lt 60 -and -not $d; $i++) { Start-Sleep 1; try { $x = Runtime; $b = Api $x "/api/brand"; $d = $x } catch { } }
$from = $b.version; Write-Host "published version $from is open"
Api $d "/api/sessions" @{ name = "update-me"; folder = "Shop/Prod"; protocol = "ssh"; host = "192.0.2.7"; port = 2022; username = "ops"; auth = "password"; password = "pw-1"; save_password = $true; tunnels = @(@{ type = "L"; listen_host = "127.0.0.1"; listen_port = 15432; dest_host = "shopdb"; dest_port = 5432 }) } | Out-Null
Api $d "/api/settings" @{ font_size = 17; theme = "arctic" } | Out-Null
Start-Sleep 2; $oldPid = $d.pid

Start-Process $Setup -ArgumentList $quiet -Wait
Ok "the open copy was closed by the installer" (-not (Get-Process -Id $oldPid -ErrorAction SilentlyContinue))
./tests/windows/gui_launch.ps1 -Exe (Exe) -Label 8b-updated
Ok "the new version starts and shows its page" (-not $LASTEXITCODE)
Start-Process (Exe) | Out-Null; $d = $null
for ($i = 0; $i -lt 60 -and -not $d; $i++) { Start-Sleep 1; try { $x = Runtime; $b = Api $x "/api/brand"; $d = $x } catch { } }
$want = (Select-String -Path dvsynq\__init__.py -Pattern '__version__ = "(.+?)"').Matches[0].Groups[1].Value
Ok "version $from became $want" ($b.version -eq $want)
$st = Api $d "/api/state"; $s = @($st.sessions.sessions) | Where-Object { $_.name -eq "update-me" }
Ok "the session is there with folder, port and user" ($s -and $s.folder -eq "Shop/Prod" -and $s.port -eq 2022 -and $s.username -eq "ops")
Ok "its tunnel too" ($s.tunnels[0].listen_port -eq 15432 -and $s.tunnels[0].dest_host -eq "shopdb")
$g = $st.settings
Ok "font size and theme are kept" ($g.font_size -eq 17 -and $g.theme -eq "arctic")
python -c "from dvsynq.config import Store; st = Store(); s = next(x for x in st.sessions if x['name'] == 'update-me'); raise SystemExit(0 if st.session_password(s['id']) == 'pw-1' else 1)"
Ok "the saved password can still be read" (-not $LASTEXITCODE)
Ok "one program folder, no second copy" (@(Get-ChildItem "$env:LOCALAPPDATA\Programs" -Recurse -Filter DVSynq.exe).Count -eq 1)
Get-Process DVSynq -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Host "UPDATE $from -> ${want}: $bad failed"
if ($bad) { exit 1 }
exit 0
