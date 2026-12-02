# Do AI / Kaito — 0.49.0

Windows desktop assistant with a compact animated companion, multi-provider chat,
local music, voice commands, workspaces and opt-in connected services.

## Kaito accounts

Kaito opens a registration/login window on first use. Successful login creates
a Windows-protected remembered session; subsequent launches open the assistant.
After signing in, use the person icon in the top bar or Settings → My profile
to edit your name, email, photo and password. The rounded account windows use Kaito's
mascot and soft mint accents. The first account keeps the previous
installation's data; later accounts use separate app workspaces. Logout stops the
assistant, removes the remembered session and returns to sign-in. See [account setup](docs/ACCOUNTS.md).
Existing AI agents remain the app's AI functionality. The standalone coursework
agent-comparison entry has been removed from the application navigation.

## 0.47 desktop release

The compact home view has a bottom dock for messengers, agents and mail. Scroll
down with the mouse wheel or a two-finger touchpad gesture to open the equally
sized tools dashboard: timer, Windows media controls, clipboard and utilities.
Scroll up to return home. Hover over icons for their labels.

Music shows the active Windows media session, cover and timeline; supported
players allow seeking. Spotify Premium/API credentials are not required for
Windows media controls. This does not provide Spotify catalogue streaming.

Binance offers read-only Spot balances and USDⓈ-M Futures views. Credentials are
entered in the application and stored in Windows credential storage. No trading
or withdrawals are implemented. No account credentials are included in this repo.

Voice commands use the selected Kazakh, Russian or English language. Wake and
automatic command capture use a local playback reference to reduce computer
speaker echo. Audio reference buffers stay in RAM; this is not speaker identity
verification. Online voice/providers require the corresponding opt-in settings.

See [publishing instructions](docs/GITHUB-RELEASE.md) and
[release notes](docs/RELEASE-0.47.md).

## Use

Run `DoAI.exe` from the complete release folder. Keep `_internal` alongside it.
Music opens a local library: use **+** to add audio files; favorites, search, seek,
volume, repeat and shuffle are available. No music-service subscription is required for local files.
The library references your files; removing a library entry does not delete the original.
Spotify is not offered in the music panel in this release.

Settings → Voice: select a character, then choose the default, system, natural or
custom voice. Male/female natural voices are available for Kazakh, Russian and English.
Online voices require the existing consent. System voice availability depends on Windows.
The folder button imports a local voice sample for the selected character; custom speech
requires the separately installed voice runtime. Importing a sample does not download it.
These are configurable voices, not official anime actors' voices.

## Install

Use `dist/installer/DoAI-0.38.0-Setup.exe`. It installs for the current Windows user,
creates an uninstaller and offers an optional desktop shortcut. Keep several GB free
for the full local voice and speech models. Static developer libraries and headers are
excluded from the installer; runtime DLLs and model weights are retained. The portable
folder remains usable without installation. User settings are retained when uninstalling.

## Develop (Windows, Python 3.11+)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Providers, microphone and third-party accounts are configured in the application.
Local models and optional voice/iPhone/messenger runtimes are not stored in Git.
Use `build/island.ps1` for the Windows release build; it downloads the documented
optional dependencies/models and requires several GB of free disk space.

```powershell
python -m pip install pytest
python -m pytest -q
.\build\island.ps1 -Python .\.venv\Scripts\python.exe
```

## GitHub source package

`python tools/package_source.py` produces `publish/DoAI-source-0.38.0.zip` from a
reviewed allowlist of source directories. It excludes installed runtimes, build output,
local configuration, account sessions, model weights and test output. Upload extracted
source to a repository; publish executable bundles separately as Releases.
No repository is created and no data is uploaded by the packaging command.

## Limits and privacy

External agents need their own configured account or local model. Quotas depend on the
provider; unavailable balances are not invented. File operations and account actions
retain their confirmation controls. Microphone, camera and continuous screen context
remain opt-in. Account login, iPhone pairing and protected streaming depend on the
service/device and are not guaranteed by passing local tests. Instagram login restrictions
cannot be bypassed. See `MESSENGERS.md` for connection details.

Local settings live under `%APPDATA%/DoAI`; secrets use Windows credential storage.
Do not upload that directory or voice samples. See `THIRD_PARTY_NOTICES.md` and
`third_party/` for bundled components. Character artwork and trademarks are not granted
a blanket open-source license by this repository. Review asset rights before public distribution.

Historical development notes: `docs/CHANGELOG.md`.
