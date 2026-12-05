param([int]$Port = 8088)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$portable = Join-Path $root '.runtime/php/php.exe'
$phpCommand = Get-Command php -ErrorAction SilentlyContinue
$php = if (Test-Path -LiteralPath $portable) { $portable } elseif ($phpCommand) { $phpCommand.Source } else { throw 'PHP 8.2+ with pdo_sqlite is required.' }
$phpArgs = @()
if ($php -eq $portable) {
    $phpArgs = @('-n', '-d', ('extension_dir=' + (Join-Path $root '.runtime/php/ext')), '-d', 'extension=pdo_sqlite', '-d', 'extension=pdo_mysql', '-d', 'display_errors=Off', '-d', 'log_errors=On', '-d', 'date.timezone=Asia/Tokyo')
}
Push-Location $root
try {
    if (!(Test-Path -LiteralPath 'storage/portal.sqlite') -and !$env:PORTAL_DSN -and !(Test-Path -LiteralPath 'config.local.php')) {
        & $php @phpArgs scripts/import.php
        if ($LASTEXITCODE -ne 0) { throw 'Database import failed.' }
    }
    Write-Host "H3 Incover Portal: http://127.0.0.1:$Port/ (Ctrl+C to stop)"
    & $php @phpArgs -S "127.0.0.1:$Port" -t public router.php
} finally { Pop-Location }
