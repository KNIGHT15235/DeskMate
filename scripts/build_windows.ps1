[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Python,
    [string]$Uv = 'uv',
    [switch]$SkipSync
)
$ErrorActionPreference = 'Stop'
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if ($env:OS -ne 'Windows_NT') { throw 'Build with native Windows Python.' }
$buildPython = Join-Path $repo '.venv-r8-build\Scripts\python.exe'
Push-Location $repo
$savedEnvironment = @{}
$names = @('UV_PROJECT_ENVIRONMENT','UV_CACHE_DIR','UV_PYTHON_DOWNLOADS','PYINSTALLER_CONFIG_DIR','PYTHONUTF8','QT_QPA_PLATFORM')
foreach ($name in $names) { $savedEnvironment[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
try {
    $env:UV_PROJECT_ENVIRONMENT = Join-Path $repo '.venv-r8-build'
    $env:UV_CACHE_DIR = Join-Path $repo 'build\uv-cache'
    $env:UV_PYTHON_DOWNLOADS = 'never'
    $env:PYINSTALLER_CONFIG_DIR = Join-Path $repo 'build\pyinstaller-cache'
    $env:PYTHONUTF8 = '1'
    $env:QT_QPA_PLATFORM = 'offscreen'
    if ((& $Uv --version) -notmatch '^uv 0\.11\.8 ') { throw 'Use uv 0.11.8 for this preview build.' }
    & $Python -c 'import sys; assert sys.platform == "win32" and sys.version_info[:3] == (3,12,7), sys.version'
    if ($LASTEXITCODE -ne 0) { throw 'This preview was verified with Windows Python 3.12.7.' }
    if (-not $SkipSync) {
        & $Uv sync --locked --extra desktop --no-dev --python $Python
        if ($LASTEXITCODE -ne 0) { throw 'Runtime lock installation failed.' }
        & $Uv pip install --python $buildPython --require-hashes -r packaging/windows/requirements-build.txt
        if ($LASTEXITCODE -ne 0) { throw 'Build tool installation failed.' }
    }
    & $Uv pip check --python $buildPython
    if ($LASTEXITCODE -ne 0) { throw 'Build environment dependency check failed.' }
    & $buildPython -s -B scripts/prepare_windows_build.py
    if ($LASTEXITCODE -ne 0) { throw 'Build metadata generation failed.' }
    & $buildPython -s -B -m PyInstaller --noconfirm --clean --distpath dist --workpath build/windows/pyinstaller packaging/windows/DeskMate.spec
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
    & $buildPython -s -B scripts/verify_windows_bundle.py --bundle dist/DeskMate --audit-only
    if ($LASTEXITCODE -ne 0) { throw 'Bundle content audit failed.' }
    Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $repo 'dist\DeskMate\DeskMate.exe')
} finally {
    foreach ($name in $names) { [Environment]::SetEnvironmentVariable($name, $savedEnvironment[$name], 'Process') }
    Pop-Location
}
