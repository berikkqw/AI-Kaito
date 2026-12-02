# Native iPhone runtime

Do AI uses the **pymobiledevice3 11.49.1** Python SDK in a separate, short-lived helper process. The source is [doronz88/pymobiledevice3](https://github.com/doronz88/pymobiledevice3); the installed wheel is from [PyPI](https://pypi.org/project/pymobiledevice3/11.49.1/). The SDK is GPL-3.0-or-later; dependencies carry their own licenses. Preserve the shipped license inventory and license texts when redistributing the bundle. Do AI does not modify the installed SDK source.

## Reproduce the dependency environment

Use the same Python ABI and architecture as the frozen Do AI application. This release was built with Windows x64 CPython 3.12.14. The adjacent `requirements.txt` pins all 92 installed distributions; it is not a cryptographic lockfile.

```powershell
python -m pip install --target .iphone-deps --no-compile --disable-pip-version-check -r third_party/iphone-runtime/requirements.txt
```

Run this from the workspace root into a new or empty `.iphone-deps` directory. Do not merge these dependencies into Do AI's main `.deps`: the SDK needs newer versions of several libraries. `build/island.spec` copies this directory to `iphone-runtime` beside `DoAI.exe`, excluding bytecode caches. Keep distribution metadata and native extension DLLs. The process bootstrap adds the sidecar to `sys.path`, adds native DLL directories, and imports SDK modules dynamically. The main UI/AI process does not import the SDK.

The native phone implementation is `doai/services/iphone_native.py`. The `--iphone-helper request.json response.json` entry point runs before the GUI/AI imports. Requests and responses are temporary files under Do AI's local app-data directory; raw pairing records, keys and complete device dictionaries are never serialized into these files or UI state.

## Supported operations and prerequisites

The default phone panel is native and does not open Safari. Read-only discovery lists USBMUX devices and `_apple-mobdev2._tcp` advertisements. It does not pair, browse files or access messages/photos. Connect is explicit. Device overview exports an allowlist of name, model, iOS version, battery, storage and transport. File browsing is restricted to the media area exposed by Apple AFC; only explicitly selected files are copied to the computer. Installed-app browsing requests names and versions only. There are no install, uninstall, jailbreak, account-login, deletion or screen-control operations.

On Windows, the Apple Mobile Device service/drivers supplied by Apple's software must be available for USB and Apple trust lookup. Previously granted trust on this same computer is reused. New trust is requested only after clicking the USB trust action and still requires confirmation on the unlocked phone. Network connections never create new trust. The pinned SDK's TCP client is initialized first to learn the device identifier, then only that device's existing Apple trust record is validated; this avoids the SDK's hostname-as-pair-record-filename behavior on IPv6/Windows.

Wi-Fi must be enabled for the trusted device. The native panel exposes an explicit Wi-Fi-enable action while connected through USB. Apple also documents initial USB setup and its Wi-Fi-sync option: [Sync content over Wi-Fi in Apple Devices](https://support.apple.com/guide/devices-windows/sync-content-over-wi-fi-mchl388b22c3/windows). USB trust alone does not guarantee that a device advertises wireless access. Unlock the phone and use the same local network; if wireless was never enabled, connect USB once to enable it. iPhone hotspot, firewall, network isolation, iOS power state and iOS service availability can prevent discovery or connection. Manual private-IP connection is available, but does not bypass trust or those restrictions.

This is not complete iPhone filesystem access, screen mirroring, remote touch control or access to private application databases. AFC can expose only media made available by iOS; iCloud-only photos may not be locally present. Files are copied individually with a 256 MiB limit. Directory pages contain at most 400 entries. Links and path traversal are refused. Files are never automatically opened; executable and unsupported extensions are saved with `.download` and the UI opens their containing folder instead. Downloads run in a bounded subprocess; cancellation kills only that owned helper and removes its partial transfer.

The older local HTTPS transfer feature remains an explicit optional fallback under connection options. It has not been downgraded to HTTP and its certificate checks have not been bypassed.

## Verification and limits

`tests/test_iphone_native.py` uses synthetic SDK replies to verify trust rules, address/path validation, paging, download bounds, cancellation and stale-result handling. `tools/check_iphone_native.py` renders native states in Kazakh, Russian and English with synthetic data only. `.test-data/check030-iphone.ps1` runs the frozen helper's diagnostic and read-only discovery operations in an isolated data directory and reports only device counts, never identifiers.

On the development computer, SDK loading and the Apple USB service were verified. At the time of the release check there were no USB devices or Wi-Fi advertisements, so real phone file transfers and installed-app enumeration could not be verified. Tests do not claim otherwise. Actual phone media is read only after the user explicitly selects a connected device and opens its files.

Frozen packaging also copies the matching Python standard-library `plistlib.py` into the isolated sidecar; it is required by dynamic Apple protocol imports and retains the Python runtime license.
