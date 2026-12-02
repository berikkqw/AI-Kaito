"""Windows shell, startup and global hotkey integration."""
import ctypes
import csv
import os
import re
import subprocess
import sys
from threading import Event
import webbrowser
from pathlib import Path
from urllib.parse import urlparse
import json
import base64
import time
import shutil


ALIASES = {
    "chrome": "chrome.exe", "edge": "msedge.exe", "notepad": "notepad.exe",
    "calc": "calc.exe", "calculator": "calc.exe", "explorer": "explorer.exe",
    "word": "winword.exe", "excel": "excel.exe", "paint": "mspaint.exe",
    "vscode": "Code.exe", "terminal": "wt.exe", "minecraft": "minecraft://",
}


def animation_effects() -> bool:
    """Respect Windows client-area animation accessibility preferences."""
    if sys.platform != 'win32':
        return True
    value = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(value), 0)
    return bool(value.value)


def relay_credential(value: str | None = None) -> str:
    """Read/write a single user-scoped generic Credential Manager entry."""
    if sys.platform!='win32':return ''
    from ctypes import wintypes as w
    class Credential(ctypes.Structure):
        _fields_=[('Flags',w.DWORD),('Type',w.DWORD),('TargetName',w.LPWSTR),('Comment',w.LPWSTR),
                  ('LastWritten',w.FILETIME),('CredentialBlobSize',w.DWORD),('CredentialBlob',ctypes.POINTER(ctypes.c_ubyte)),
                  ('Persist',w.DWORD),('AttributeCount',w.DWORD),('Attributes',ctypes.c_void_p),('TargetAlias',w.LPWSTR),('UserName',w.LPWSTR)]
    api=ctypes.windll.advapi32
    target='DoAI.Island.Relay.v1'
    api.CredReadW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,ctypes.POINTER(ctypes.POINTER(Credential))]
    api.CredReadW.restype=w.BOOL
    api.CredFree.argtypes=[ctypes.c_void_p]
    if value is not None:
        raw=value.encode('utf-16-le');buffer=(ctypes.c_ubyte*len(raw)).from_buffer_copy(raw)
        item=Credential(Type=1,TargetName=target,CredentialBlobSize=len(raw),CredentialBlob=buffer,Persist=2,UserName='relay')
        api.CredWriteW.argtypes=[ctypes.POINTER(Credential),w.DWORD];api.CredWriteW.restype=w.BOOL
        if not api.CredWriteW(ctypes.byref(item),0):raise OSError('credential_write_failed')
        return value
    pointer=ctypes.POINTER(Credential)()
    if not api.CredReadW(target,1,0,ctypes.byref(pointer)):return ''
    try:return ctypes.string_at(pointer.contents.CredentialBlob,pointer.contents.CredentialBlobSize).decode('utf-16-le')
    finally:api.CredFree(pointer)


def open_project(folder: str):
    path=Path(folder).resolve()
    if not path.is_dir():raise ValueError('invalid_folder')
    executable=shutil.which('code.exe')
    if executable:subprocess.Popen([executable,str(path)],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    else:os.startfile(str(path))


def foreground_identity():
    if sys.platform!='win32':return {}
    from ctypes import wintypes as w
    api=desktop_api();hwnd=api.GetForegroundWindow();pid=w.DWORD()
    api.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
    text=ctypes.create_unicode_buffer(1024);api.GetWindowTextW(hwnd,text,len(text))
    return {'window_id':f'{int(hwnd)}:{pid.value}','title':text.value}


def clipboard_excluded() -> bool:
    """Honor the Windows no-history flags before reading any clipboard content."""
    if sys.platform!='win32':return False
    from ctypes import wintypes as w
    api=ctypes.windll.user32
    api.RegisterClipboardFormatW.argtypes=[w.LPCWSTR];api.RegisterClipboardFormatW.restype=w.UINT
    for name in ('ExcludeClipboardContentFromMonitorProcessing','Clipboard Viewer Ignore','application/x-keepassxc'):
        if api.IsClipboardFormatAvailable(api.RegisterClipboardFormatW(name)):return True
    identifier=api.RegisterClipboardFormatW('CanIncludeInClipboardHistory')
    if not api.IsClipboardFormatAvailable(identifier):return False
    if not api.OpenClipboard(None):return True
    try:
        api.GetClipboardData.argtypes=[w.UINT];api.GetClipboardData.restype=w.HANDLE
        kernel=ctypes.windll.kernel32
        kernel.GlobalLock.argtypes=[w.HGLOBAL];kernel.GlobalLock.restype=ctypes.c_void_p
        kernel.GlobalUnlock.argtypes=[w.HGLOBAL]
        handle=api.GetClipboardData(identifier);address=kernel.GlobalLock(handle)
        if not address:return True
        try:return ctypes.cast(address,ctypes.POINTER(w.DWORD)).contents.value==0
        finally:kernel.GlobalUnlock(handle)
    finally:api.CloseClipboard()


def read_clipboard_text():
    if clipboard_excluded():return {'error':'clipboard_excluded'}
    from ctypes import wintypes as w
    api=ctypes.windll.user32;kernel=ctypes.windll.kernel32
    api.GetClipboardData.argtypes=[w.UINT];api.GetClipboardData.restype=w.HANDLE
    kernel.GlobalLock.argtypes=[w.HGLOBAL];kernel.GlobalLock.restype=ctypes.c_void_p
    kernel.GlobalUnlock.argtypes=[w.HGLOBAL]
    if not api.OpenClipboard(None):raise OSError('clipboard_busy')
    try:
        handle=api.GetClipboardData(13)
        if not handle:return ''
        address=kernel.GlobalLock(handle)
        if not address:return ''
        try:return ctypes.wstring_at(address)[:100000]
        finally:kernel.GlobalUnlock(handle)
    finally:api.CloseClipboard()


def volume_control(value=None,mute=None):
    """Called in a worker thread with its own COM apartment."""
    import comtypes
    comtypes.CoInitialize()
    try:
        from pycaw.pycaw import AudioUtilities
        endpoint=AudioUtilities.GetSpeakers().EndpointVolume
        if value is not None:
            value=float(value)
            if not 0<=value<=100:raise ValueError('invalid_volume')
            endpoint.SetMasterVolumeLevelScalar(value/100,None)
        if mute is not None:endpoint.SetMute(bool(mute),None)
        return {'value':round(endpoint.GetMasterVolumeLevelScalar()*100),'muted':bool(endpoint.GetMute())}
    finally:comtypes.CoUninitialize()


_media_artwork_cache = (None, '', 0)

def media_control(action='status',source='current',position=None,expected_title=None):
    import asyncio
    async def run():
        global _media_artwork_cache
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
        manager=await GlobalSystemMediaTransportControlsSessionManager.request_async()
        sessions=list(manager.get_sessions())
        if source=='spotify':session=next((s for s in sessions if 'spotify' in s.source_app_user_model_id.lower()),None)
        elif source not in ('current','local',''):session=next((s for s in sessions if s.source_app_user_model_id==source),None)
        else:session=next((s for s in sessions if int(s.get_playback_info().playback_status)==4),None) or manager.get_current_session()
        if session is None:return {'available':True,'session':False,'title':'','artist':'','playing':False,'position':0,'duration':0}
        actions={'play':'try_play_async','pause':'try_pause_async','toggle':'try_toggle_play_pause_async','next':'try_skip_next_async','previous':'try_skip_previous_async'}
        if action=='seek':
            import math
            value=float(position)
            if not math.isfinite(value):raise ValueError('invalid_position')
            props=await session.try_get_media_properties_async()
            if expected_title is not None and props.title!=expected_title:raise ValueError('track_changed')
            timeline=session.get_timeline_properties()
            duration=(timeline.end_time-timeline.start_time).total_seconds()
            if duration<=0 or not session.get_playback_info().controls.is_playback_position_enabled:raise OSError('seek_unavailable')
            value=max(0,min(duration,value))+timeline.start_time.total_seconds()
            if not await session.try_change_playback_position_async(round(value*10000000)):raise OSError('media_action_failed')
        elif action in actions:
            if not await getattr(session,actions[action])():raise OSError('media_action_failed')
            # Transport acknowledgement can precede the session's state event.
            # Read after that event instead of publishing the pre-command state.
            if action in ('play','pause'):
                expected=4 if action=='play' else 5
                for _ in range(6):
                    if int(session.get_playback_info().playback_status)==expected:break
                    await asyncio.sleep(.05)
        elif action!='status':raise ValueError('invalid_media_action')
        props=await session.try_get_media_properties_async()
        timeline=session.get_timeline_properties()
        state=session.get_playback_info()
        result={'available':True,'session':True,'source':session.source_app_user_model_id,'title':props.title,'artist':props.artist,'playing':int(state.playback_status)==4,
                  'position':max(0,(timeline.position-timeline.start_time).total_seconds()),'duration':max(0,(timeline.end_time-timeline.start_time).total_seconds()),'artwork':'','sampledAt':time.time()*1000}
        result['seekable']=bool(result['duration']>0 and getattr(getattr(state,'controls',None),'is_playback_position_enabled',False))
        # Windows reports the position at last_updated_time, not at query time.
        if result['playing'] and result['duration']>0:
            from datetime import datetime, timezone
            stamp=timeline.last_updated_time
            if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=timezone.utc)
            elapsed=max(0,min(result['duration'],(datetime.now(timezone.utc)-stamp).total_seconds()))
            result['position']=min(result['duration'],result['position']+elapsed*(state.playback_rate or 1))
        cache_key=(result['source'],props.title,props.artist,getattr(props,'album_title',''),getattr(props,'track_number',0))
        cached_key,cached_art,cached_at=_media_artwork_cache
        if cached_art and cache_key==cached_key and time.monotonic()-cached_at<30:
            result['artwork']=cached_art
            return result
        if props.thumbnail:
            try:
                from winrt.windows.storage.streams import DataReader
                stream=await asyncio.wait_for(props.thumbnail.open_read_async(),timeout=.6)
                if stream.size<=2000000:
                    reader=DataReader(stream);await asyncio.wait_for(reader.load_async(stream.size),timeout=.6)
                    buffer=bytearray(stream.size);reader.read_bytes(buffer)
                    result['artwork']='data:'+stream.content_type+';base64,'+base64.b64encode(buffer).decode()
                    reader.close()
                stream.close()
            except Exception:pass
        _media_artwork_cache=(cache_key,result['artwork'],time.monotonic())
        return result
    async def bounded():return await asyncio.wait_for(run(),timeout=3)
    return asyncio.run(bounded())


def open_spotify():
    os.startfile('spotify:')


def hotkey_down(name:str):
    codes={'Right Ctrl':0xA3,'Right Alt':0xA5,'F8':0x77,'F9':0x78}
    return sys.platform=='win32' and name in codes and bool(ctypes.windll.user32.GetAsyncKeyState(codes[name])&0x8000)


class LoopbackCapture:
    """WASAPI shared-mode loopback using the documented IAudioCaptureClient API."""
    def __enter__(self):
        import comtypes
        from comtypes import COMMETHOD,GUID,IUnknown
        from ctypes import POINTER,c_uint32,c_uint64,c_ubyte,HRESULT
        from pycaw.api.audioclient import IAudioClient
        from pycaw.pycaw import AudioUtilities
        class Capture(IUnknown):
            _iid_=GUID('{C8ADBD64-E71E-48A0-A4DE-185C395CD317}')
            _methods_=[
                COMMETHOD([],HRESULT,'GetBuffer',(['out'],POINTER(POINTER(c_ubyte)),'data'),(['out'],POINTER(c_uint32),'frames'),(['out'],POINTER(c_uint32),'flags'),(['out'],POINTER(c_uint64),'device'),(['out'],POINTER(c_uint64),'performance')),
                COMMETHOD([],HRESULT,'ReleaseBuffer',(['in'],c_uint32,'frames')),
                COMMETHOD([],HRESULT,'GetNextPacketSize',(['out'],POINTER(c_uint32),'frames'))]
        comtypes.CoInitialize();self.format=None;self.client=None
        try:
            device=AudioUtilities.GetSpeakers()
            self.client=device._dev.Activate(IAudioClient._iid_,comtypes.CLSCTX_ALL,None).QueryInterface(IAudioClient)
            self.format=self.client.GetMixFormat()
            fmt=self.format.contents
            self.channels=fmt.nChannels;self.bits=fmt.wBitsPerSample;self.tag=fmt.wFormatTag
            if self.tag==0xFFFE:
                self.tag=ctypes.c_uint32.from_address(ctypes.addressof(fmt)+24).value
            if (self.tag,self.bits) not in ((3,32),(1,16),(1,32)):raise OSError('unsupported_audio_format')
            self.client.Initialize(0,0x00020000,1000000,0,self.format,None)
            self.capture=self.client.GetService(Capture._iid_).QueryInterface(Capture)
            self.client.Start()
            return self
        except Exception:
            self.__exit__(None,None,None);raise

    def read(self):
        import numpy as np
        chunks=[]
        while self.capture.GetNextPacketSize():
            data,frames,flags,_,_=self.capture.GetBuffer()
            try:
                if flags&2:audio=np.zeros(frames*self.channels,dtype=np.float32)
                else:
                    raw=ctypes.string_at(data,frames*self.channels*self.bits//8)
                    dtype='<f4' if self.tag==3 else '<i2' if self.bits==16 else '<i4'
                    audio=np.frombuffer(raw,dtype=dtype).astype(np.float32)
                    if self.tag!=3:audio/=float(2**(self.bits-1))
                chunks.append(audio.reshape(-1,self.channels).mean(axis=1))
            finally:self.capture.ReleaseBuffer(frames)
        return np.concatenate(chunks) if chunks else np.zeros(0,dtype=np.float32)

    def __exit__(self,*args):
        import comtypes
        if self.client:
            try:self.client.Stop()
            except Exception:pass
        self.capture=None;self.client=None
        if self.format:
            ctypes.windll.ole32.CoTaskMemFree.argtypes=[ctypes.c_void_p]
            ctypes.windll.ole32.CoTaskMemFree(self.format)
        comtypes.CoUninitialize()


def recognize_speech(language: str, cancelled: Event) -> str:
    """Prefer bundled multilingual Whisper, then an installed local SAPI recognizer."""
    from . import local_voice
    if local_voice.available():
        return local_voice.recognize(language, cancelled)
    if sys.platform != 'win32' or language not in {'en', 'ru', 'kk'}:
        raise ValueError('voice_error')
    script = r'''
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Speech
$engineInfo = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() | Where-Object { $_.Culture.TwoLetterISOLanguageName -eq 'LANGUAGE' } | Select-Object -First 1
if (-not $engineInfo) { throw 'No installed recognizer for this language' }
$recognizer = [System.Speech.Recognition.SpeechRecognitionEngine]::new($engineInfo)
try {
    $recognizer.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
    $recognizer.SetInputToDefaultAudioDevice()
    $recognizer.BabbleTimeout = [TimeSpan]::FromSeconds(10)
    $recognizer.EndSilenceTimeout = [TimeSpan]::FromSeconds(1)
    $result = $recognizer.Recognize([TimeSpan]::FromSeconds(12))
    if ($result) { @{text=$result.Text} | ConvertTo-Json -Compress }
    else { @{text=''} | ConvertTo-Json -Compress }
} finally { $recognizer.Dispose() }
'''.replace('LANGUAGE', language)
    command = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    executable = str(Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe')
    process = subprocess.Popen([executable, '-NoProfile', '-NonInteractive', '-EncodedCommand', command], stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
    deadline = time.monotonic() + 25
    try:
        while True:
            if cancelled.is_set() or time.monotonic() >= deadline:
                process.terminate()
                process.communicate(timeout=5)
                return ''
            try:
                output, errors = process.communicate(timeout=0.1)
                if process.returncode:
                    raise ValueError('voice_error')
                return json.loads(output.decode('utf-8-sig'))['text']
            except subprocess.TimeoutExpired:
                continue
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)


def open_application(app_name: str) -> str:
    name = app_name.strip()
    if not name or not re.fullmatch(r"[\w .-]{1,100}", name):
        raise ValueError("Invalid application name")
    target = ALIASES.get(name.lower(), name)
    if sys.platform == "win32" and name.lower()=='minecraft':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,'minecraft'):pass
        except OSError:
            folders=[Path(os.environ.get('APPDATA',''))/'Microsoft/Windows/Start Menu/Programs',Path(os.environ.get('PROGRAMDATA',''))/'Microsoft/Windows/Start Menu/Programs']
            matches=[p for folder in folders if folder.is_dir() for p in folder.rglob('*.lnk') if p.stem.casefold() in ('minecraft','minecraft launcher')]
            if not matches:raise FileNotFoundError('Minecraft launcher is not installed')
            target=str(matches[0])
    if sys.platform == "win32":
        os.startfile(target)
    else:
        subprocess.Popen([target])
    return f"Opened {name}"


def open_website(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Only http/https websites are allowed")
    if not webbrowser.open(url):
        raise OSError("Browser could not be opened")
    return f"Opened {url}"


def open_file(path: str) -> str:
    target = Path(path).resolve()
    if not target.is_file():
        raise FileNotFoundError(path)
    if sys.platform == "win32":
        os.startfile(str(target))
    else:
        subprocess.Popen(["xdg-open", str(target)])
    return f"Opened {target.name}"


def editable_path(path: str) -> Path:
    """Mutations are limited to ordinary local files, not system or app data."""
    target = Path(path)
    if not target.is_absolute() or str(target).startswith(('\\\\', '//')) or any(char in str(target) for char in '*?\x00'):
        raise ValueError('invalid_path')
    if any(part.is_symlink() or (part.exists() and hidden_or_system(part)) for part in (target, *target.parents) if part != Path(part.anchor)):
        raise ValueError('protected_path')
    resolved = target.resolve()
    protected = [Path(os.environ.get(key, r'C:\Windows')).resolve() for key in ('SystemRoot', 'ProgramFiles', 'ProgramFiles(x86)', 'ProgramData')]
    from .config import data_dir
    protected.extend([data_dir().resolve(), Path(__file__).resolve().parent])
    if resolved == Path(resolved.anchor) or any(resolved == root or root in resolved.parents for root in protected):
        raise ValueError('protected_path')
    if ':' in str(resolved)[2:]:
        raise ValueError('invalid_path')
    return resolved


def create_folder(path: str) -> dict:
    target = editable_path(path)
    target.mkdir(parents=False, exist_ok=False)
    return {'created': str(target), 'verified': target.is_dir()}


def copy_file(source: str, destination: str) -> dict:
    source_path, target = editable_path(source), editable_path(destination)
    if not source_path.is_file():
        raise ValueError('not_a_file')
    with source_path.open('rb') as incoming, target.open('xb') as outgoing:
        shutil.copyfileobj(incoming, outgoing)
    return {'copied': str(target), 'verified': target.stat().st_size == source_path.stat().st_size}


def move_file(source: str, destination: str) -> dict:
    source_path, target = editable_path(source), editable_path(destination)
    if sys.platform != 'win32' or not source_path.is_file() or target.exists():
        raise ValueError('invalid_move')
    # Windows rename never replaces an existing destination; other drives fail safely.
    source_path.rename(target)
    return {'moved': str(target), 'verified': target.is_file() and not source_path.exists()}


def recycle_file(path: str) -> dict:
    target = editable_path(path)
    if sys.platform != 'win32' or not target.is_file():
        raise ValueError('not_a_file')
    from ctypes import wintypes
    class FileOperation(ctypes.Structure):
        _fields_ = [('hwnd', wintypes.HWND), ('function', wintypes.UINT), ('source', wintypes.LPCWSTR), ('destination', wintypes.LPCWSTR), ('flags', ctypes.c_ushort), ('aborted', wintypes.BOOL), ('mappings', ctypes.c_void_p), ('title', wintypes.LPCWSTR)]
    paths = ctypes.create_unicode_buffer(str(target) + '\0\0')
    operation = FileOperation()
    operation.function = 3
    operation.source = ctypes.cast(paths, wintypes.LPCWSTR)
    operation.flags = 0x0040 | 0x0100  # ALLOWUNDO + SIMPLEPROGRESS; keep shell confirmations
    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
    if result or operation.aborted:
        raise OSError('recycle_failed')
    return {'removed': str(target), 'verified': not target.exists()}


def read_text_file(path: str) -> dict:
    target = Path(path).resolve()
    if not target.is_file() or target.suffix.lower() not in {'.txt', '.md', '.csv', '.json', '.log'} or target.stat().st_size > 100_000:
        raise ValueError('unsupported_file')
    return {'path': str(target), 'text': target.read_text(encoding='utf-8-sig')}


def desktop_api():
    if sys.platform != 'win32':
        raise OSError('windows_only')
    from ctypes import wintypes as w
    api = ctypes.windll.user32
    signatures = {
        'GetWindowTextW': ([w.HWND, w.LPWSTR, ctypes.c_int], ctypes.c_int),
        'GetWindowThreadProcessId': ([w.HWND, ctypes.POINTER(w.DWORD)], w.DWORD),
        'GetForegroundWindow': ([], w.HWND), 'SetForegroundWindow': ([w.HWND], w.BOOL),
        'IsWindowVisible': ([w.HWND], w.BOOL), 'IsWindow': ([w.HWND], w.BOOL), 'IsIconic': ([w.HWND], w.BOOL),
        'ShowWindow': ([w.HWND, ctypes.c_int], w.BOOL),
        'GetClientRect': ([w.HWND, ctypes.POINTER(w.RECT)], w.BOOL),
        'ClientToScreen': ([w.HWND, ctypes.POINTER(w.POINT)], w.BOOL),
        'WindowFromPoint': ([w.POINT], w.HWND), 'GetAncestor': ([w.HWND, w.UINT], w.HWND),
        'PostMessageW': ([w.HWND, w.UINT, w.WPARAM, w.LPARAM], w.BOOL),
    }
    for name, (arguments, result) in signatures.items():
        getattr(api, name).argtypes, getattr(api, name).restype = arguments, result
    return api


def list_windows() -> list[dict]:
    from ctypes import wintypes as w
    api, result = desktop_api(), []
    callback_type = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def visit(hwnd, _):
        pid = w.DWORD()
        api.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if api.IsWindowVisible(hwnd) and pid.value != os.getpid():
            title, rect = ctypes.create_unicode_buffer(1024), w.RECT()
            api.GetWindowTextW(hwnd, title, len(title))
            api.GetClientRect(hwnd, ctypes.byref(rect))
            if title.value:
                result.append({'window_id': f'{int(hwnd)}:{pid.value}', 'title': title.value, 'width': rect.right, 'height': rect.bottom})
        return True
    api.EnumWindows.argtypes = [callback_type, w.LPARAM]
    api.EnumWindows(callback_type(visit), 0)
    return result[:50]


def target_window(window_id: str, title: str, focus=False):
    from ctypes import wintypes as w
    api = desktop_api()
    handle, expected_pid = map(int, window_id.split(':'))
    actual_pid, actual_title = w.DWORD(), ctypes.create_unicode_buffer(1024)
    api.GetWindowThreadProcessId(handle, ctypes.byref(actual_pid))
    api.GetWindowTextW(handle, actual_title, len(actual_title))
    if not api.IsWindow(handle) or actual_pid.value != expected_pid or expected_pid == os.getpid() or actual_title.value != title:
        raise ValueError('window_changed')
    if focus:
        if api.IsIconic(handle):
            api.ShowWindow(handle, 9)
        api.SetForegroundWindow(handle)
        deadline = time.monotonic() + 0.3
        while api.GetForegroundWindow() != handle and time.monotonic() < deadline:
            time.sleep(0.02)
        if api.GetForegroundWindow() != handle:
            raise OSError('focus_refused')
    return api, handle


def control_window(window_id: str, title: str, action: str) -> dict:
    if action not in {'focus', 'minimize', 'close'}:
        raise ValueError('invalid_action')
    api, handle = target_window(window_id, title, focus=action == 'focus')
    if action == 'minimize':
        api.ShowWindow(handle, 6)
    elif action == 'close' and not api.PostMessageW(handle, 0x10, 0, 0):
        raise OSError('close_failed')
    return {'requested': action, 'window': title}


def send_keys(events):
    from ctypes import wintypes as w
    class Keyboard(ctypes.Structure):
        _fields_ = [('vk', w.WORD), ('scan', w.WORD), ('flags', w.DWORD), ('time', w.DWORD), ('extra', ctypes.c_size_t)]
    class Mouse(ctypes.Structure):
        _fields_ = [('x', w.LONG), ('y', w.LONG), ('data', w.DWORD), ('flags', w.DWORD), ('time', w.DWORD), ('extra', ctypes.c_size_t)]
    class Payload(ctypes.Union):
        _fields_ = [('keyboard', Keyboard), ('mouse', Mouse)]
    class Input(ctypes.Structure):
        _fields_ = [('kind', w.DWORD), ('payload', Payload)]
    batch = (Input * len(events))()
    for entry, (vk, scan, flags) in zip(batch, events):
        entry.kind = 1
        entry.payload.keyboard = Keyboard(vk, scan, flags, 0, 0)
    api = desktop_api()
    api.SendInput.argtypes, api.SendInput.restype = [w.UINT, ctypes.POINTER(Input), ctypes.c_int], w.UINT
    if api.SendInput(len(batch), batch, ctypes.sizeof(Input)) != len(batch):
        raise OSError('input_failed')


def type_text(window_id: str, title: str, text: str) -> dict:
    if len(text) > 2000 or any(ord(char) < 32 for char in text):
        raise ValueError('single_line_text_only')
    target_window(window_id, title, focus=True)
    encoded = text.encode('utf-16-le')
    units = [int.from_bytes(encoded[index:index + 2], 'little') for index in range(0, len(encoded), 2)]
    send_keys([(0, unit, flag) for unit in units for flag in (4, 6)])
    return {'typed_characters': len(text), 'window': title, 'content_verified': False}


def press_shortcut(window_id: str, title: str, shortcut: str) -> dict:
    keys = {'enter': [13], 'escape': [27], 'tab': [9], 'backspace': [8], 'left': [37], 'up': [38], 'right': [39], 'down': [40]}
    keys.update({f'ctrl+{key.lower()}': [17, ord(key)] for key in 'ACVSZ'})
    chosen = keys.get(shortcut.lower())
    if not chosen:
        raise ValueError('unsupported_shortcut')
    target_window(window_id, title, focus=True)
    send_keys([(key, 0, 0) for key in chosen] + [(key, 0, 2) for key in reversed(chosen)])
    return {'sent': shortcut, 'window': title, 'result_verified': False}


def mouse_action(window_id: str, title: str, x: str, y: str, action: str) -> dict:
    from ctypes import wintypes as w
    if action not in {'move', 'click', 'double_click', 'scroll_up', 'scroll_down'}:
        raise ValueError('invalid_action')
    api, handle = target_window(window_id, title, focus=True)
    rect, point = w.RECT(), w.POINT(int(x), int(y))
    api.GetClientRect(handle, ctypes.byref(rect))
    if not (0 <= point.x < rect.right and 0 <= point.y < rect.bottom):
        raise ValueError('outside_window')
    api.ClientToScreen(handle, ctypes.byref(point))
    if api.GetAncestor(api.WindowFromPoint(point), 2) != handle:
        raise ValueError('window_obscured')
    if not api.SetCursorPos(point.x, point.y):
        raise OSError('cursor_failed')
    if action in {'click', 'double_click'}:
        for _ in range(2 if action == 'double_click' else 1):
            api.mouse_event(0x0002, 0, 0, 0, 0)
            api.mouse_event(0x0004, 0, 0, 0, 0)
    elif action.startswith('scroll_'):
        api.mouse_event(0x0800, 0, 0, 120 if action == 'scroll_up' else -120, 0)
    return {'sent': action, 'window': title, 'result_verified': False}


def search_files(query: str, folder: str | None = None, cancelled: Event | None = None) -> list[str]:
    roots = [Path(folder)] if folder else default_folders()
    found: list[str] = []
    for root in roots:
        if not root.is_dir() or hidden_or_system(root):
            continue
        for current, dirs, files in os.walk(root):
            if cancelled is not None and cancelled.is_set():
                return found
            dirs[:] = [part for part in dirs if not hidden_or_system(Path(current) / part) and part.lower() not in {"appdata", "system volume information", "$recycle.bin"}]
            for file in files:
                if query.casefold() in file.casefold() and not hidden_or_system(Path(current) / file):
                    found.append(str(Path(current) / file))
                    if len(found) == 20:
                        return found
    return found


class Hotkey:
    def __init__(self) -> None:
        self.registered = False

    def register(self, shortcut: str) -> bool:
        if sys.platform != "win32":
            return False
        modifiers, code = parse_hotkey(shortcut)
        self.unregister()
        self.registered = bool(ctypes.windll.user32.RegisterHotKey(None, 1, modifiers | 0x4000, code)) if code else False
        return self.registered

    def unregister(self) -> None:
        if self.registered:
            ctypes.windll.user32.UnregisterHotKey(None, 1)
            self.registered = False


def set_startup(enabled: bool) -> None:
    if sys.platform != "win32":
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            command = subprocess.list2cmdline([sys.executable]) if getattr(sys, "frozen", False) else subprocess.list2cmdline([sys.executable.replace("python.exe", "pythonw.exe"), str(Path(__file__).resolve().parent.parent / "main.py")])
            winreg.SetValueEx(key, "Do AI", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "Do AI")
            except FileNotFoundError:
                pass


def parse_hotkey(shortcut: str) -> tuple[int, int]:
    parts = [p.strip().lower() for p in shortcut.split("+")]
    if len(parts) < 2 or any(p not in {"ctrl", "alt", "shift", "win"} for p in parts[:-1]):
        return 0, 0
    modifiers = sum({"ctrl": 2, "alt": 1, "shift": 4, "win": 8}[p] for p in set(parts[:-1]))
    key = parts[-1]
    code = 0x20 if key == "space" else ord(key.upper()) if len(key) == 1 and key.isascii() and key.isalnum() else 0
    return modifiers, code


def is_hotkey_message(event_type: bytes, message: int) -> bool:
    if sys.platform != "win32" or event_type not in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
        return False
    from ctypes import wintypes
    msg = ctypes.cast(message, ctypes.POINTER(wintypes.MSG)).contents
    return msg.message == 0x0312 and msg.wParam == 1


def hidden_or_system(path: Path) -> bool:
    if path.name.startswith(".") or path.is_symlink():
        return True
    try:
        return bool(getattr(path.stat(), "st_file_attributes", 0) & (2 | 4 | 0x400))
    except OSError:
        return True


def default_folders() -> list[Path]:
    names = ["Downloads", "Documents", "Desktop"]
    folders = [Path.home() / name for name in names]
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
                for index, value in enumerate(["{374DE290-123F-4565-9164-39C4925E467B}", "Personal", "Desktop"]):
                    try:
                        folders[index] = Path(os.path.expandvars(winreg.QueryValueEx(key, value)[0]))
                    except OSError:
                        pass
        except OSError:
            pass
    return folders


def _dpapi(data: bytes, encrypt: bool) -> bytes:
    class Blob(ctypes.Structure):
        _fields_ = [("size", ctypes.c_ulong), ("data", ctypes.POINTER(ctypes.c_byte))]
    buffer = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
    result = Blob()
    function = ctypes.windll.crypt32.CryptProtectData if encrypt else ctypes.windll.crypt32.CryptUnprotectData
    if not function(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise OSError("Secret storage unavailable")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        ctypes.windll.kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        ctypes.windll.kernel32.LocalFree(result.data)


def write_secret(path: Path, value: str) -> None:
    payload = _dpapi(value.encode(), True) if sys.platform == "win32" else value.encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    try:
        if sys.platform == "win32":
            result = subprocess.run(["whoami", "/user", "/fo", "csv", "/nh"], capture_output=True, text=True, check=True, creationflags=0x08000000)
            sid = next(csv.reader(result.stdout.splitlines()))[1]
            subprocess.run(["icacls", str(path), "/inheritance:r", "/grant:r", f"*{sid}:(F)"], capture_output=True, check=True, creationflags=0x08000000)
        else:
            path.chmod(0o600)
    except Exception:
        path.unlink(missing_ok=True)
        raise OSError("Secret storage unavailable") from None


def read_secret(path: Path) -> str:
    if not path.exists():
        return ""
    payload = path.read_bytes()
    return (_dpapi(payload, False) if sys.platform == "win32" else payload).decode()
