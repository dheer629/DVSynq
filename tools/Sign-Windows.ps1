# Run from a reviewed Windows checkout. No private key material is read by this script.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{40}$')][string]$Thumbprint,
    [Parameter(Mandatory)][ValidatePattern('^https?://')][string]$TimestampUrl,
    [Parameter(Mandatory)][string]$Path,
    [switch]$VerifyOnly
)
$ErrorActionPreference = 'Stop'
$exe = (Resolve-Path -LiteralPath $Path).Path
if ($exe -notmatch '\.exe$') { throw 'Expected a Windows executable.' }
$sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
$tool = Get-ChildItem (Join-Path $sdk '*\x64\signtool.exe') |
    Sort-Object { [version]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
if (!$tool) { throw 'Install Windows SDK signing tools.' }
if (!$VerifyOnly) {
    $cert = Get-Item -LiteralPath "Cert:\CurrentUser\My\$Thumbprint"
    if (!$cert.HasPrivateKey -or $cert.NotAfter -le (Get-Date) -or $cert.NotBefore -gt (Get-Date)) {
        throw 'The selected identity must have a usable, current private key.'
    }
    $usage = $cert.Extensions | Where-Object { $_ -is [System.Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension] }
    if (!$usage -or '1.3.6.1.5.5.7.3.3' -notin $usage.EnhancedKeyUsages.Value) {
        throw 'A code signing certificate is required.'
    }
    & $tool.FullName sign /sha1 $Thumbprint /fd SHA256 /tr $TimestampUrl /td SHA256 $exe
    if ($LASTEXITCODE -ne 0) { throw 'Signing or timestamp failed.' }
}
& $tool.FullName verify /pa /all /tw $exe
if ($LASTEXITCODE -ne 0) { throw 'Authenticode verification failed.' }
$signature = Get-AuthenticodeSignature -LiteralPath $exe
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Thumbprint -ne $Thumbprint -or
    !$signature.TimeStamperCertificate) {
    throw 'Untrusted, unexpected or untimestamped publisher.'
}
Write-Host "Signature and timestamp verified for $([IO.Path]::GetFileName($exe))"
