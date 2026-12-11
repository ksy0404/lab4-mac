$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (Test-Path .env) {
    Write-Host '.env already exists. Existing secrets were preserved.'
    exit 0
}
function New-RandomHex([int]$Length) {
    $bytes = New-Object byte[] $Length
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return ([System.BitConverter]::ToString($bytes)).Replace('-', '').ToLowerInvariant()
}
$dbPassword = New-RandomHex 24
$secretKey = New-RandomHex 32
$content = [IO.File]::ReadAllText((Join-Path $PSScriptRoot '.env.example'))
$content = $content.Replace('REPLACE_WITH_RANDOM_HEX', $dbPassword).Replace('REPLACE_WITH_RANDOM_SECRET_KEY', $secretKey)
[IO.File]::WriteAllText((Join-Path $PSScriptRoot '.env'), $content, (New-Object System.Text.UTF8Encoding($false)))
Write-Host '.env created with random secrets. Do not share or commit it.'
