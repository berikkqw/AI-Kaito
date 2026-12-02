# Claude screen regions and compact dock

Open the quick panel and select the screen icon. After confirming the transfer,
drag over the part of the monitor to analyze; release to submit. Escape or the
right mouse button cancels and restores Kaito. A click without a meaningful drag
does not submit anything. Capture uses the monitor containing Kaito.

For a specific question, add **Screen help** from the dock customization menu.
This page accepts an optional question before selecting the region. Its alternate
buttons translate the selection or show guidance. Claude Code account login is
configured in the existing Claude section; the selected Anthropic API provider
is also supported when it has a key.

The overlay uses a frozen local screenshot. Only the selected pixels enter the
request, normalized against the monitor size to support DPI scaling. Capture
buffers are released after submit/cancel. Screenshots are not saved locally.
Analysis requests treat image text as untrusted content and have no desktop tools.
The full-screen voice analysis path retains its separate confirmation.

The home dock uses colored Telegram, Instagram and WhatsApp vector icons, fixed
click targets and animated icon scaling based on pointer proximity. Reduced
motion disables magnification. The dock still appears only on the home page.
Shared neutral surfaces and typography retain the compact 420 × 225 window and
the existing rounded native backdrop clipping.

Checks: `tests/test_region_picker.py`, `tests/test_claude_vision.py`,
`tools/check_region_dock.py`, and `tools/check_material_ui.py`. The UI checks use
isolated data and never upload desktop screenshots. The provider can separately
be verified with a generated arithmetic image, without any personal screen data.
