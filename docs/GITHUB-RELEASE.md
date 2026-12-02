# Publishing Do AI 0.49.0

## Source repository

Extract `DoAI-source-0.49.0.zip`. Upload the contents of its `DoAI` directory to
your GitHub repository, or initialize Git there and push to your own repository.
The archive includes application source, assets, tests and build scripts.
Dependencies, model weights, generated EXEs and local user accounts are excluded.
Never add your AppData/DoAI folder, API keys, `.env` files or messenger sessions.

## Downloadable Windows installer

Create a GitHub Release tagged `v0.49.0` and attach:

- `DoAI-0.49.0-Setup.exe`
- `SHA256SUMS.txt`
- optionally `DoAI-source-0.49.0.zip`

Put the installer in Release assets rather than committing it to the repository.
End users download and run the setup EXE. It installs per-user, creates an
uninstaller and offers a desktop shortcut. The standalone application EXE must
remain with its runtime folder; it is not a portable single-file application.

## Build from source

On Windows x64, install Python 3.12, Node.js and Inno Setup 6. From the extracted
source directory run `powershell -ExecutionPolicy Bypass -File build/island.ps1`.
The script installs dependencies and downloads the required local speech models.
Ensure `ISCC.exe` is on PATH to produce the installer. The result is written to
`dist/installer`. Building requires substantial free disk space and internet.

Install optional local models or configure AI providers in the app on each
computer. The source archive does not carry the developer's accounts or keys.

