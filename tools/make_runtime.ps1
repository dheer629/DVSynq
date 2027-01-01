# Builds runtime\ : a private, relocatable Windows Python 3.12 with every DVSynq dependency and PyInstaller
# pre-installed (same idea as DataDeco's bundled runtime). Build_EXE.bat / Run_DVSynq.bat / DVSynq_Debug.bat use it,
# so building or running from source needs no Python install, no venv, no pip and no internet.
param([string]$Version = "3.12.10", [string]$Sha256 = "0EB85C2DFCCCCF1B17352DE4C397F69194035B7D37149EACC16F1147D93DE3B8", [string]$Out = "runtime")
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = "Tls12"
$tmp = Join-Path $env:TEMP "dvsynq_rt_$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory $tmp | Out-Null
# the official "python" NuGet package is a complete, relocatable CPython (stdlib as files, pip, venv, tkinter-free)
Invoke-WebRequest -UseBasicParsing "https://www.nuget.org/api/v2/package/python/$Version" -OutFile "$tmp\python.zip"
$got = (Get-FileHash "$tmp\python.zip" -Algorithm SHA256).Hash
if ($got -ne $Sha256) { throw "python $Version from nuget.org is not the file that was tested: $got" }
Expand-Archive "$tmp\python.zip" "$tmp\pkg"
if (Test-Path $Out) { Remove-Item $Out -Recurse -Force }
Move-Item "$tmp\pkg\tools" $Out
Remove-Item $tmp -Recurse -Force
$py = Join-Path (Resolve-Path $Out) "python.exe"
& $py -m ensurepip --upgrade --default-pip
& $py -m pip install --no-warn-script-location --require-hashes -r requirements.lock
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
& $py -c "import sys, aiohttp, paramiko, webview, yaml, PyInstaller; print('runtime ready:', sys.version.split()[0], '| PyInstaller', PyInstaller.__version__)"
if ($LASTEXITCODE -ne 0) { throw "runtime check failed" }
"DVSynq AI bundled runtime - CPython $Version (python.org NuGet package) + requirements-dev.txt" | Set-Content "$Out\DVSYNQ_RUNTIME.txt"
