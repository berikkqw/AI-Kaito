param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
& $Python -m pip install --prefer-binary -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
if (-not (Test-Path -LiteralPath 'messenger-runtime/gowa.exe')) {
    & $Python tools/download_messenger_runtime.py
    if ($LASTEXITCODE -ne 0) { throw 'Native messenger runtime download failed' }
}
if (-not (Test-Path -LiteralPath '.iphone-deps/pymobiledevice3/lockdown.py')) {
    & $Python -m pip install --target .iphone-deps --no-compile --prefer-binary -r third_party/iphone-runtime/requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Native iPhone runtime installation failed' }
}
& $Python tools/build_face_shader.py
if ($LASTEXITCODE -ne 0) { throw 'Facial shader build failed' }
& $Python -m PyInstaller --noconfirm --distpath dist/companion-048 --workpath build/island build/island.spec
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
& ./build/relay.ps1
if (Test-Path -LiteralPath 'models/whisper-base') {
    New-Item -ItemType Directory -Force -Path 'dist/companion-048/DoAI/models' | Out-Null
    Copy-Item -LiteralPath 'models/whisper-base' -Destination 'dist/companion-048/DoAI/models' -Recurse -Force
}
if (-not (Test-Path -LiteralPath 'models/vosk-model-small-kz-0.42/am/final.mdl')) {
    & $Python tools/download_kazakh_model.py
    if ($LASTEXITCODE -ne 0) { throw 'Kazakh model download failed' }
}
New-Item -ItemType Directory -Force -Path 'dist/companion-048/DoAI/models' | Out-Null
Copy-Item -LiteralPath 'models/vosk-model-small-kz-0.42' -Destination 'dist/companion-048/DoAI/models' -Recurse -Force
if (-not (Test-Path -LiteralPath 'models/whisper-small/model.bin')) {
    & $Python tools/download_multilingual_model.py
    if ($LASTEXITCODE -ne 0) { throw 'Multilingual model download failed' }
}
Copy-Item -LiteralPath 'models/whisper-small' -Destination 'dist/companion-048/DoAI/models' -Recurse -Force
Copy-Item -LiteralPath 'README.md','README_ISLAND.md','MESSENGERS.md','THIRD_PARTY_NOTICES.md' -Destination 'dist/companion-048/DoAI' -Force
if (Test-Path -LiteralPath 'voice-runtime/python.exe') {
    Copy-Item -LiteralPath 'voice_engine/worker.py' -Destination 'voice-runtime/engine/worker.py' -Force
    Copy-Item -LiteralPath 'voice-runtime' -Destination 'dist/companion-048/DoAI' -Recurse -Force
}
& $Python tools/collect_licenses.py
$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if ($compiler) { & $compiler.Source build/DoAI.iss }
