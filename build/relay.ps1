param([string]$Destination = 'dist/companion-048/DoAI/relay')
$ErrorActionPreference='Stop'
$compiler=Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if (-not (Test-Path -LiteralPath $compiler)) { throw 'The Windows .NET Framework compiler is unavailable. Use the Python relay fallback.' }
New-Item -ItemType Directory -Force -Path $Destination | Out-Null
$source=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../relay/Relay.cs')).Path
$output=Join-Path (Resolve-Path -LiteralPath $Destination).Path 'DoAIRelay.exe'
& $compiler /nologo /optimize+ /target:exe "/out:$output" $source
if ($LASTEXITCODE -ne 0) { throw 'Relay build failed' }
