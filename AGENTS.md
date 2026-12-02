# Project maintenance

The user requests automatic cleanup after each completed change or release.

- Remove obsolete generated releases, superseded installers/source archives, temporary build outputs, test data and caches after verifying the replacement works.
- Keep the current source, assets, tests, documentation, required dependencies/models, latest working executable and latest distribution artifacts.
- Preserve build metadata or helpers still needed to reproduce the current executable. Update references before removing their inputs.
- Never delete user settings, accounts, API credentials, personal files, unrelated projects or unique design/report deliverables during cleanup.
- Before recursive deletion, resolve and verify each target is inside this project and is an obsolete generated artifact. Account for hardlinks and running executable paths.
- Report cleanup briefly. This standing request authorizes routine cleanup without asking again.
