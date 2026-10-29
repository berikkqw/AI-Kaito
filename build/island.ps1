param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
& $Python -m pip install --only-binary=:all: -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
& $Python -m PyInstaller --noconfirm --distpath dist/fast-voice-017 --workpath build/island build/island.spec
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
& ./build/relay.ps1
if (Test-Path -LiteralPath 'models/whisper-base') {
    New-Item -ItemType Directory -Force -Path 'dist/fast-voice-017/DoAI/models' | Out-Null
    Copy-Item -LiteralPath 'models/whisper-base' -Destination 'dist/fast-voice-017/DoAI/models' -Recurse -Force
}
Copy-Item -LiteralPath 'README.md','README_ISLAND.md','THIRD_PARTY_NOTICES.md' -Destination 'dist/fast-voice-017/DoAI' -Force
if (Test-Path -LiteralPath 'voice-runtime/python.exe') {
    Copy-Item -LiteralPath 'voice_engine/worker.py' -Destination 'voice-runtime/engine/worker.py' -Force
    Copy-Item -LiteralPath 'voice-runtime' -Destination 'dist/fast-voice-017/DoAI' -Recurse -Force
}
& $Python tools/collect_licenses.py
$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if ($compiler) { & $compiler.Source build/DoAI.iss }
