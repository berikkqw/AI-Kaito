# Detached Claude window

Open Claude from Kaito's panel to show a separate 640×440 logical-pixel window,
clamped to the available screen. The interface uses a rounded macOS-style title
bar: red/yellow hide without terminating a Claude process; green toggles the
larger reading size. Drag the title bar to move it, or the lower-right corner to
resize. Pin keeps it visible when Kaito hides. Unpinned windows hide and restore
with Kaito; an explicitly hidden window stays hidden until opened again.

The pane is loaded on first use and retained when hidden, including its draft
and selected project. The prompt and streamed answer now live inside this window.
Enter submits; Shift+Enter inserts a line. Sonnet/Opus/Haiku and project selection
are available above the transcript. Each turn uses a hidden Claude Code process
and resumes the same session ID. Completed processes exit to release memory.
The stop button terminates only the owned process tree. Hide does not stop work.

Native tool permission requests appear with the exact tool input and Allow/Deny
buttons. No permission-bypass flag is used. Installed Claude commands are listed
by the Skills button; callable slash commands can be entered in the prompt.
Login starts the official browser sign-in flow from a hidden process. This is a
streaming Claude Code host, not an ANSI terminal emulator for arbitrary shells.
The transcript, draft, project and Claude session ID are atomically saved as
UTF-8 in the user's `claude-console.json`, at most twice a second while streaming.
They restore after restarting Kaito; the next message resumes the saved Claude
session. A task interrupted by quitting Kaito is not automatically replayed.
Corrupt history is preserved and reported instead of overwritten.

Transport fields follow Anthropic's official
[control protocol implementation](https://github.com/anthropics/claude-agent-sdk-python/blob/main/src/claude_agent_sdk/_internal/query.py).

`DoAI.exe --claude-window` opens the pane on a fresh application launch.

Validation: `tools/check_claude_window.py` exercises the actual Qt buttons,
size toggle, pin, paired hide/restore, retained content and manual coordinates,
explicit hide and reopen, and checks for QML warnings using isolated data.
No account access or Claude execution is performed by that check.
Six protocol regression tests cover stream de-duplication, initialization,
concurrent-send exclusion, exact permission routing, deny/cancel and unsupported
requests. A live two-turn Claude check returned the remembered test token using
the same session ID, without opening a console.
A live Write-tool check requested one permission, received approval for only the
synthetic test path/content, and created the expected file. Test artifacts were
removed after verification.

Persistence validation covers Unicode, draft/session/project restore, interrupted
tasks and preservation of malformed history. The Qt lifecycle check keeps a real
synthetic worker alive while hiding, adds a response while hidden, reopens the
window and restores the saved transcript/draft into a fresh controller.

The compiled relay now reads piped input and writes responses explicitly as
UTF-8, avoiding the Windows OEM codepage that corrupted Kazakh/Russian questions.
`tools/check_relay_ui.py` checks unescaped Unicode through the compiled helper,
authenticated relay, Qt question form and answer response. Long question options
wrap within the viewport with no horizontal scrollbar.
