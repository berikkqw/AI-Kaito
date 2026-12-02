# Builds the Do AI update installer using the dependencies already stored in this project
# (.deps, .builddeps, models). No downloads. Run through build_update.bat in the project root.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$root = (Get-Location).Path
$version = '0.49.0'
$dist = 'dist/companion-048/DoAI'

function Test-Python312([string]$exe, [string[]]$prefix) {
    try {
        $out = & $exe @prefix -c "import sys;print('%d.%d' % sys.version_info[:2])" 2>$null
        return ($LASTEXITCODE -eq 0 -and "$out".Trim() -eq '3.12')
    } catch { return $false }
}

# The bundled packages are built for Python 3.12, so exactly that version is required.
$pyExe = $null; $pyPre = @()
$candidates = @(
    @{ exe = 'py'; pre = @('-3.12') },
    @{ exe = 'python'; pre = @() },
    @{ exe = 'python3.12'; pre = @() },
    @{ exe = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"; pre = @() },
    @{ exe = "$env:ProgramFiles\Python312\python.exe"; pre = @() },
    @{ exe = 'C:\Python312\python.exe'; pre = @() }
)
foreach ($item in $candidates) {
    if (Test-Python312 $item.exe $item.pre) { $pyExe = $item.exe; $pyPre = $item.pre; break }
}
if (-not $pyExe) {
    Write-Host 'Searching for Python 3.12 ...'
    $places = @("$env:USERPROFILE\.codex", "$env:USERPROFILE\.cache", "$env:LOCALAPPDATA\Programs") | Where-Object { Test-Path -LiteralPath $_ }
    if ($places) { $files = Get-ChildItem -Path $places -Recurse -Filter python.exe -ErrorAction SilentlyContinue | Select-Object -First 60 } else { $files = @() }
    foreach ($file in $files) {
        if ((Split-Path $file.DirectoryName -Leaf) -eq 'voice-runtime') { continue }
        if (Test-Python312 $file.FullName @()) { $pyExe = $file.FullName; break }
    }
}
if (-not $pyExe) {
    Write-Host ''
    Write-Host 'Python 3.12 was not found on this computer.' -ForegroundColor Yellow
    Write-Host 'Install Python 3.12 (64-bit) from https://www.python.org/downloads/ and run this file again.'
    exit 1
}
Write-Host "Python: $pyExe $pyPre"

$env:PYTHONPATH = "$root\.builddeps;$root\.deps;$root"
$env:PYTHONNOUSERSITE = '1'
function Invoke-Py {
    & $script:pyExe @script:pyPre @args
    if ($LASTEXITCODE -ne 0) { throw "Step failed: python $args" }
}

Invoke-Py -c "import PySide6, PyInstaller"
foreach ($need in @('messenger-runtime/gowa.exe', '.iphone-deps/pymobiledevice3/lockdown.py', 'models/vosk-model-small-kz-0.42/am/final.mdl', 'models/whisper-small/model.bin')) {
    if (-not (Test-Path -LiteralPath $need)) { throw "Missing build input: $need (run build/island.ps1 once with internet access)" }
}

Write-Host ''
Write-Host '[1/5] Checking that the interface loads without errors ...'
$uiOk = $true
try { Invoke-Py tools/check_release_ui.py } catch { $uiOk = $false; Write-Host $_ -ForegroundColor Yellow }
if (-not $uiOk) {
    Write-Host 'The interface check reported a problem (see above).' -ForegroundColor Yellow
    $answer = Read-Host 'Build anyway? (y/N)'
    if ($answer -notmatch '^[yY]') { exit 1 }
}

Write-Host ''
Write-Host '[2/5] Building DoAI.exe (this takes several minutes) ...'
Invoke-Py -m PyInstaller --noconfirm --distpath dist/companion-048 --workpath build/island build/island.spec
& ./build/relay.ps1

Write-Host ''
Write-Host '[3/5] Adding speech models, documents and the voice runtime ...'
New-Item -ItemType Directory -Force -Path "$dist/models" | Out-Null
if (Test-Path -LiteralPath 'models/whisper-base') { Copy-Item -LiteralPath 'models/whisper-base' -Destination "$dist/models" -Recurse -Force }
Copy-Item -LiteralPath 'models/vosk-model-small-kz-0.42' -Destination "$dist/models" -Recurse -Force
Copy-Item -LiteralPath 'models/whisper-small' -Destination "$dist/models" -Recurse -Force
Copy-Item -LiteralPath 'README.md','README_ISLAND.md','MESSENGERS.md','THIRD_PARTY_NOTICES.md' -Destination $dist -Force
if (Test-Path -LiteralPath 'voice-runtime/python.exe') {
    Copy-Item -LiteralPath 'voice_engine/worker.py' -Destination 'voice-runtime/engine/worker.py' -Force
    Copy-Item -LiteralPath 'voice-runtime' -Destination $dist -Recurse -Force
}
Invoke-Py tools/collect_licenses.py

Write-Host ''
Write-Host '[4/5] Packing the installer (large file, please wait) ...'
$iscc = Join-Path $root '.builddeps\inno\ISCC.exe'
if (-not (Test-Path -LiteralPath $iscc)) {
    $command = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if (-not $command) { throw 'Inno Setup compiler (ISCC.exe) was not found.' }
    $iscc = $command.Source
}
& $iscc build/DoAI.iss
if ($LASTEXITCODE -ne 0) { throw 'Installer build failed' }

Write-Host ''
Write-Host '[5/5] Publishing ...'
$setupName = "DoAI-$version-Setup.exe"
New-Item -ItemType Directory -Force -Path 'publish' | Out-Null
Move-Item -LiteralPath "dist/installer/$setupName" -Destination "publish/$setupName" -Force
$hash = (Get-FileHash -LiteralPath "publish/$setupName" -Algorithm SHA256).Hash.ToLower()
Set-Content -LiteralPath "publish/SHA256SUMS-$version.txt" -Value "$hash  $setupName" -Encoding ascii

Write-Host ''
Write-Host "Done: $root\publish\$setupName" -ForegroundColor Green
$answer = Read-Host 'Close Do AI and install the update now? (y/N)'
if ($answer -match '^[yY]') { Start-Process -FilePath (Join-Path $root "publish\$setupName") }
