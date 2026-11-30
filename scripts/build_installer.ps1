[CmdletBinding()]
param([string]$IsccPath)
$ErrorActionPreference = 'Stop'
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$bundle = Join-Path $repo 'dist\DeskMate'
$python = Join-Path $repo '.venv-r8-build\Scripts\python.exe'
if (-not $IsccPath) {
    $found = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($found) { $IsccPath = $found.Source }
    if (-not $IsccPath) {
        foreach ($base in @(${env:ProgramFiles(x86)}, $env:ProgramFiles, (Join-Path $env:LOCALAPPDATA 'Programs'))) {
            if ($base) {
                $candidate = Join-Path $base 'Inno Setup 7\ISCC.exe'
                if (Test-Path -LiteralPath $candidate -PathType Leaf) { $IsccPath = $candidate; break }
            }
        }
    }
}
if (-not $IsccPath -or -not (Test-Path -LiteralPath $IsccPath -PathType Leaf)) {
    throw 'Inno Setup 7.1.1 x64 compiler not found. No installer was created. See docs/deskmate-release.md; no tools are downloaded or installed by this script.'
}
# Inno 7's launcher has a 0.0.0.0 PE ProductVersion. Query the engine instead.
$compiler = (& $IsccPath --version | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $compiler -ne '7.1.1') { throw "Expected Inno Setup 7.1.1; found $compiler" }
Write-Host "Inno Setup compiler: $compiler ($IsccPath)"
& $python -s -B (Join-Path $repo 'scripts\verify_windows_bundle.py') --bundle $bundle --audit-only
if ($LASTEXITCODE -ne 0) { throw 'Bundle audit failed; installer was not built.' }
$info = Get-Content -LiteralPath (Join-Path $bundle '_internal\likecc\desktop\build-info.json') -Raw | ConvertFrom-Json
$output = Join-Path $repo 'dist'
$icon = Join-Path $repo 'build\windows\metadata\DeskMate.ico'
$parameters = @("/DBundleDir=$bundle", "/DOutputDir=$output", "/DIconFile=$icon",
    "/DDesktopVersion=$($info.version)", "/DWindowsVersion=$($info.windows_version -join '.')",
    (Join-Path $repo 'packaging\windows\DeskMate.iss'))
& $IsccPath @parameters
if ($LASTEXITCODE -ne 0) { throw 'Inno compiler failed; do not distribute an old Setup artifact.' }
$setup = Join-Path $output "DeskMate-Setup-$($info.version).exe"
Get-Item -LiteralPath $setup | Select-Object FullName,Length
Get-FileHash -Algorithm SHA256 -LiteralPath $setup
