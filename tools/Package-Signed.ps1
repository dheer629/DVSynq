# Build both packages from the same signed executable on an approved Windows signing host.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Thumbprint,
    [Parameter(Mandatory)][string]$TimestampUrl
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    $version = python -c 'import dvsynq;print(dvsynq.__version__)'
    if ($LASTEXITCODE -ne 0 -or $version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid application version.' }
    if (Test-Path dist) { throw 'Use a clean checkout with no dist folder.' }
    $argsSign = @{ Thumbprint=$Thumbprint; TimestampUrl=$TimestampUrl }
    $inno = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
    if (!(Test-Path $inno)) { throw 'Install Inno Setup 6.' }
    python -m PyInstaller --clean --noconfirm DVSynq.spec
    if ($LASTEXITCODE -ne 0) { throw 'Build failed.' }
    $app = 'dist\DVSynq\DVSynq.exe'
    & "$PSScriptRoot\Sign-Windows.ps1" @argsSign -Path $app
    python -m dvsynq.verify make dist\DVSynq                # the signature changed the program: a new list of files
    if ($LASTEXITCODE -ne 0) { throw 'List of files failed.' }
    $smoke = Start-Process -FilePath $app -ArgumentList '--smoke' -PassThru -Wait
    if ($smoke.ExitCode -ne 0) { throw 'Signed application smoke test failed.' }
    & $inno installer\DVSynq.iss
    if ($LASTEXITCODE -ne 0) { throw 'Installer compilation failed.' }
    $setup = "dist\DVSynq-Setup-$version.exe"
    & "$PSScriptRoot\Sign-Windows.ps1" @argsSign -Path $setup
    Copy-Item installer\dvsynq.cmd, Smoke_Test.bat, DVSynq_Debug.bat, README.md, CHANGELOG.md dist\DVSynq\
    $portable = "dist\DVSynq-Windows-$version.zip"
    Compress-Archive -Path dist\DVSynq -DestinationPath $portable -CompressionLevel Optimal
    Expand-Archive -LiteralPath $portable -DestinationPath dist\check
    $copy = 'dist\check\DVSynq\DVSynq.exe'
    & "$PSScriptRoot\Sign-Windows.ps1" @argsSign -VerifyOnly -Path $copy
    if ((Get-FileHash $app).Hash -ne (Get-FileHash $copy).Hash) { throw 'Portable executable mismatch.' }
    $setup, $portable | ForEach-Object {
        $item = Get-FileHash -Algorithm SHA256 -LiteralPath $_
        "$($item.Hash.ToLowerInvariant())  $([IO.Path]::GetFileName($item.Path))"
    } | Set-Content dist\SHA256SUMS.txt -Encoding ascii
    Write-Host 'Packages are staged for acceptance testing. Nothing has been published.'
} finally { Pop-Location }
