"""Native, explicitly opened iPhone media browser over Apple's trusted link.

The optional SDK runs in a bounded child process, isolated from the AI/UI
dependencies. Discovery never pairs or reads media. No browser, HTTP downgrade,
jailbreak, remote shell, deletion or device writes are exposed here.
"""
from __future__ import annotations

import asyncio
from contextlib import suppress
import importlib
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid

from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, QUrl
from ..config import data_dir

SDK_VERSION='11.49.1'
MAX_DOWNLOAD=256*1024*1024
MAX_ENTRIES=400
SAFE_OPEN={'.jpg','.jpeg','.png','.webp','.gif','.heic','.heif','.mp4','.mov','.m4a','.mp3','.wav','.txt','.pdf'}


def runtime_directory():
    return Path(sys.executable).parent/'iphone-runtime' if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[2]/'.iphone-deps'


def normalize_remote_path(value):
    if not isinstance(value,str) or len(value)>1024 or '\\' in value or any(ord(c)<32 for c in value):raise ValueError('invalid_path')
    parts=PurePosixPath('/'+value.lstrip('/')).parts
    if '..' in parts or any(':' in part for part in parts):raise ValueError('invalid_path')
    return str(PurePosixPath(*parts))


def private_address(value):
    try:address=ipaddress.ip_address(str(value).strip())
    except ValueError:raise ValueError('invalid_address')
    if not address.is_private or address.is_loopback or address.is_unspecified or address.is_multicast:raise ValueError('invalid_address')
    return str(address)


def safe_download_name(remote):
    name=PurePosixPath(normalize_remote_path(remote)).name
    name=re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_',name).strip(' .')[:140] or 'file'
    if Path(name).suffix.lower() not in SAFE_OPEN:name+='.download'
    return uuid.uuid4().hex[:10]+'-'+name


def error_code(error):
    name=type(error).__name__
    if isinstance(error,ValueError) and str(error) in {'invalid_path','invalid_address','file_large','not_file','not_directory','symlink_blocked','unpaired','usb_required'}:return str(error)
    if isinstance(error,(ImportError,ModuleNotFoundError)):return 'dependency_missing'
    if isinstance(error,(TimeoutError,asyncio.TimeoutError)):return 'timeout'
    if name in {'NotPairedError','InvalidHostIDError','FatalPairingError','PairingDialogResponsePendingError'}:return 'trust_required'
    if name in {'PasswordRequiredError','PasscodeRequiredError','GetProhibitedError','MCProtectedError'}:return 'unlock_required'
    if name=='UserDeniedPairingError':return 'trust_declined'
    if name=='ConnectionFailedToUsbmuxdError':return 'apple_service_unavailable'
    if name in {'NoDeviceConnectedError','DeviceNotFoundError','BadDevError'}:return 'device_missing'
    if isinstance(error,PermissionError):return 'access_denied'
    return 'connection_error'


def execute_helper(payload,cancelled,timeout=30):
    root=Path(__file__).resolve().parents[2]
    jobs=data_dir()/'native-phone'/'jobs';jobs.mkdir(parents=True,exist_ok=True)
    directory=Path(tempfile.mkdtemp(prefix='request-',dir=jobs))
    request=directory/'request.json';response=directory/'response.json'
    payload=dict(payload)
    if payload.get('operation')=='download':payload['downloadPrefix']=uuid.uuid4().hex
    request.write_text(json.dumps(payload),encoding='utf-8')
    if getattr(sys,'frozen',False):args=[sys.executable,'--iphone-helper',str(request),str(response)]
    else:
        bootstrap="import sys;sys.path[:0]=['.deps','.'];from doai.services.iphone_native import helper_main;raise SystemExit(helper_main())"
        args=[sys.executable,'-c',bootstrap,'--iphone-helper',str(request),str(response)]
    process=None
    try:
        if cancelled.is_set():raise InterruptedError()
        environment=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
        process=subprocess.Popen(args,cwd=root,env=environment,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        deadline=time.monotonic()+timeout
        while process.poll() is None:
            if cancelled.wait(.1):raise InterruptedError()
            if time.monotonic()>deadline:raise TimeoutError()
        if not response.exists() or response.stat().st_size>2*1024*1024:raise RuntimeError('helper_failed')
        value=json.loads(response.read_text(encoding='utf-8'))
        if not isinstance(value,dict):raise RuntimeError('helper_failed')
        return value
    finally:
        if process and process.poll() is None:
            process.kill()
            with suppress(subprocess.TimeoutExpired):process.wait(timeout=3)
        # Terminating a child skips its finally block. Remove only this job's
        # partial file, never other transfers or completed downloads.
        if payload.get('downloadPrefix'):
            folder=(data_dir()/'native-phone'/'downloads').resolve()
            if folder.is_dir():
                for partial in folder.glob(payload['downloadPrefix']+'-*.part'):
                    if partial.resolve().is_relative_to(folder):
                        with suppress(OSError):partial.unlink()
        # This directory is generated beneath our private jobs root only.
        if directory.resolve().is_relative_to(jobs.resolve()):shutil.rmtree(directory,ignore_errors=True)


class IPhoneNative(QObject):
    changed=Signal()
    _done=Signal(int,str,object)
    def __init__(self,parent=None,runner=execute_helper):
        super().__init__(parent);self.runner=runner;self.generation=0;self.cancelled=threading.Event()
        self.busy=False;self.status='idle';self.error='';self.devices=[];self.selected={};self.info={};self.path='/';self.files=[];self.downloads=[];self.mux_available=None;self.offset=0;self.total=0;self.apps=[]
        self._done.connect(self._completed)
        self.poll=QTimer(self);self.poll.setInterval(12000);self.poll.timeout.connect(self._poll_presence)

    @Property('QVariantMap',notify=changed)
    def state(self):
        return dict(status=self.status,busy=self.busy,error=self.error,devices=self.devices,selected=self.selected.get('id',''),
                    info=self.info,path=self.path,files=self.files,downloads=self.downloads,connected=self.status=='connected',
                    dependencyReady=(runtime_directory()/'pymobiledevice3'/'lockdown.py').is_file(),appleService=self.mux_available,offset=self.offset,total=self.total,apps=self.apps)

    def _run(self,operation,extra=None,timeout=30):
        if self.busy:return
        self.busy=True;self.error='';generation=self.generation;cancelled=self.cancelled
        payload=dict(operation=operation,device=dict(self.selected),**(extra or {}))
        self.changed.emit()
        def work():
            try:result=self.runner(payload,cancelled,timeout)
            except InterruptedError:return
            except Exception as error:result=dict(ok=False,error=error_code(error))
            if not cancelled.is_set():self._done.emit(generation,operation,result)
        threading.Thread(target=work,daemon=True,name='DoAI native iPhone').start()

    @Slot(int,str,object)
    def _completed(self,generation,operation,result):
        if generation!=self.generation:return
        self.busy=False
        if not result.get('ok'):
            self.error=result.get('error','connection_error')
            if operation in ('connect','pair','presence'):
                self.status='trust' if self.error in ('trust_required','unpaired','trust_declined','usb_required') else 'disconnected'
                self.files=[];self.poll.stop()
            self.changed.emit();return
        if operation=='discover':
            self.devices=result.get('devices',[]);self.mux_available=result.get('appleService')
            if not self.devices:self.error='device_missing' if self.mux_available else 'apple_service_unavailable'
        elif operation in ('connect','pair','wifi','presence'):
            self.info=result.get('info',self.info);self.status='connected';self.poll.start()
        elif operation=='browse':self.path=result['path'];self.files=result['files'];self.offset=result.get('offset',0);self.total=result.get('total',len(self.files))
        elif operation=='apps':self.apps=result['apps']
        elif operation=='download':
            row=result['file'];path=Path(row['path']);row['preview']=''
            if path.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.gif'):
                from PySide6.QtGui import QImageReader
                size=QImageReader(str(path)).size()
                if size.isValid() and 0<size.width()*size.height()<=25_000_000:row['preview']=QUrl.fromLocalFile(str(path)).toString()
            self.downloads=(self.downloads+[row])[-8:]
        self.changed.emit()

    @Slot()
    def refresh(self):self._run('discover')

    @Slot(str)
    def connectDevice(self,identifier):
        device=next((dict(row) for row in self.devices if row['id']==identifier),None)
        if device is None or self.busy:return
        self.selected=device;self.files=[];self.info={};self.path='/';self.status='connecting';self._run('connect')

    @Slot(str)
    def connectAddress(self,address):
        if self.busy:return
        try:host=private_address(address)
        except ValueError:self.error='invalid_address';self.changed.emit();return
        self.selected=dict(id='tcp:'+host,name='iPhone',transport='Wi-Fi',host=host,port=62078)
        self.files=[];self.info={};self.path='/';self.status='connecting';self._run('connect')

    @Slot(str)
    def pairDevice(self,identifier):
        device=next((dict(row) for row in self.devices if row['id']==identifier),None)
        if device is None or self.busy:return
        if device.get('transport')!='USB':self.error='usb_required';self.changed.emit();return
        self.selected=device;self.status='pairing';self._run('pair',timeout=55)

    @Slot()
    def enableWifi(self):
        if self.status=='connected' and self.selected.get('transport')=='USB':self._run('wifi')

    @Slot(str)
    def browse(self,path):
        if self.status!='connected' or self.busy:return
        try:path=normalize_remote_path(path)
        except ValueError:self.error='invalid_path';self.changed.emit();return
        self._run('browse',dict(path=path))

    @Slot(int)
    def browsePage(self,direction):
        if self.status=='connected' and not self.busy:
            offset=max(0,self.offset+(MAX_ENTRIES if direction>0 else -MAX_ENTRIES))
            if offset<self.total:self._run('browse',dict(path=self.path,offset=offset))

    @Slot()
    def listApps(self):
        if self.status=='connected' and not self.busy:self._run('apps')

    @Slot(str)
    def download(self,path):
        if self.status!='connected' or self.busy:return
        row=next((r for r in self.files if r.get('path')==path and not r.get('directory')),None)
        if not row:return
        self._run('download',dict(path=normalize_remote_path(path)),timeout=125)

    @Slot(str)
    def openDownload(self,identifier):
        row=next((r for r in self.downloads if r.get('id')==identifier),None)
        if row:
            path=Path(row['path']).resolve();folder=(data_dir()/'native-phone'/'downloads').resolve()
            if path.is_relative_to(folder) and path.is_file():
                from PySide6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(path if path.suffix.lower() in SAFE_OPEN else path.parent)))

    def _poll_presence(self):
        if self.status=='connected' and not self.busy:self._run('presence')

    @Slot()
    def disconnect(self):
        self.generation+=1;self.cancelled.set();self.cancelled=threading.Event();self.poll.stop();self.busy=False
        self.status='idle';self.error='';self.selected={};self.info={};self.files=[];self.downloads=[];self.apps=[];self.path='/';self.offset=0;self.total=0;self.changed.emit()

    def stop(self):self.disconnect()


def helper_main(argv=None):
    argv=list(sys.argv if argv is None else argv)
    try:
        index=argv.index('--iphone-helper');request=Path(argv[index+1]);response=Path(argv[index+2])
        jobs=(data_dir()/'native-phone'/'jobs').resolve()
        if not request.resolve().is_relative_to(jobs) or response.parent.resolve()!=request.parent.resolve():return 2
        if request.stat().st_size>8192:return 2
        payload=json.loads(request.read_text(encoding='utf-8'))
        value=asyncio.run(asyncio.wait_for(_helper_operation(payload),115 if payload.get('operation')=='download' else 48 if payload.get('operation')=='pair' else 22))
    except Exception as error:value=dict(ok=False,error=error_code(error))
    try:response.write_text(json.dumps(value,ensure_ascii=False),encoding='utf-8')
    except (OSError,UnboundLocalError):return 2
    return 0 if value.get('ok') else 1


async def _helper_operation(payload):
    sdk=_load_sdk()
    operation=payload.get('operation')
    if operation=='diagnostics':return dict(ok=True,sdk=SDK_VERSION,runtime=True)
    if operation=='discover':return await _discover(sdk)
    if operation not in {'connect','pair','wifi','presence','browse','download','apps'}:raise ValueError('invalid_operation')
    device=payload.get('device',{})
    client=await _open_device(sdk,device,pair=operation=='pair')
    try:
        if operation=='wifi':
            if device.get('transport')!='USB':raise ValueError('usb_required')
            await client.set_enable_wifi_connections(True)
        if operation in {'connect','pair','wifi','presence'}:
            return dict(ok=True,info=await _device_info(client,device))
        if operation=='apps':
            module=importlib.import_module('pymobiledevice3.services.installation_proxy')
            async with module.InstallationProxyService(client) as service:
                return dict(ok=True,apps=await _installed_apps(service))
        path=normalize_remote_path(payload.get('path','/'))
        async with sdk['afc'].AfcService(client) as afc:
            if operation=='browse':return await _browse_files(afc,path,payload.get('offset',0))
            return await _download_file(afc,path,payload.get('downloadPrefix'))
    finally:await client.close()


_DLL_HANDLES=[]
def _load_sdk():
    """This function runs only in a child; PyInstaller must not collect this SDK."""
    runtime=runtime_directory()
    if not (runtime/'pymobiledevice3'/'lockdown.py').is_file():raise ModuleNotFoundError('iphone-runtime')
    # pywin32's wheel .pth is not processed by sys.path insertion.
    for folder in [runtime,runtime/'win32',runtime/'win32'/'lib',runtime/'pythonwin']:
        if folder.is_dir():sys.path.insert(0,str(folder))
    if hasattr(os,'add_dll_directory'):
        for folder in [runtime,runtime/'pywin32_system32',runtime/'win32',*runtime.glob('*.libs')]:
            if folder.is_dir():_DLL_HANDLES.append(os.add_dll_directory(str(folder)))
    # importlib deliberately keeps the optional dependency graph out of the GUI.
    return {name:importlib.import_module('pymobiledevice3.'+module) for name,module in
            [('mux','usbmux'),('lockdown','lockdown'),('bonjour','bonjour'),('records','pair_records'),('afc','services.afc')]}


async def _discover(sdk):
    async def mux_devices():
        try:
            devices=await asyncio.wait_for(sdk['mux'].list_devices(),4)
            rows=[dict(id='mux:'+d.connection_type+':'+d.serial,serial=d.serial,
                       name='iPhone / iPad',transport=d.connection_type) for d in devices[:32]
                  if d.connection_type in {'USB','Network'}]
            return rows,True
        except Exception:return [],False
    async def network_devices():
        rows=[];seen=set()
        try:
            async for answer in sdk['bonjour'].iter_browse_mobdev2(timeout=3):
                if answer.port!=62078:continue
                for address in answer.addresses:
                    try:host=private_address(address.full_ip)
                    except ValueError:continue
                    if host in seen:continue
                    seen.add(host)
                    rows.append(dict(id='tcp:'+host,host=host,port=62078,name='iPhone / iPad',transport='Wi-Fi'))
                    # Prefer the first (usually IPv4) address, one row per advert.
                    break
                if len(rows)>=32:break
        except Exception:pass
        return rows
    (mux_rows,available),network_rows=await asyncio.gather(mux_devices(),network_devices())
    return dict(ok=True,devices=mux_rows+network_rows,appleService=available)


async def _open_device(sdk,device,pair=False):
    cache=data_dir()/'native-phone'/'pairing';cache.mkdir(parents=True,exist_ok=True)
    transport=device.get('transport')
    if pair and transport!='USB':raise ValueError('usb_required')
    if transport in {'USB','Network'}:
        serial=device.get('serial','')
        if not re.fullmatch(r'[A-Za-z0-9-]{8,80}',serial):raise ValueError('invalid_device')
        client=await sdk['lockdown'].create_using_usbmux(serial=serial,connection_type=transport,
                  autopair=pair,pair_timeout=40 if pair else None,label='Do AI',pairing_records_cache_folder=cache)
    elif transport=='Wi-Fi':
        host=private_address(device.get('host',''))
        # SDK 11.49.1's create_using_tcp replaces its identifier with hostname
        # before validating Trust. IPv6 then becomes a Windows pair-record
        # filename, which may fail before UDID lookup. Initialize the pinned
        # client without autopair, identify the phone, then validate only its
        # existing Apple record. Never generate or offer a new network pairing.
        service=await sdk['lockdown'].ServiceConnection.create_using_tcp(host,62078)
        client=None
        try:
            client=sdk['lockdown'].TcpLockdownClient(service,host_id=sdk['records'].generate_host_id(),
                        hostname=host,label='Do AI',pairing_records_cache_folder=cache)
            await client._initialize()
            identifier=client.udid
            if not isinstance(identifier,str) or not re.fullmatch(r'[A-Za-z0-9-]{8,80}',identifier):raise ValueError('unpaired')
            record=await sdk['records'].get_preferred_pair_record(identifier,cache)
            if not record:raise ValueError('unpaired')
            client.pair_record=record
            await client.validate_pairing()
        except BaseException:
            await (client.close() if client is not None else service.close())
            raise
    else:raise ValueError('invalid_device')
    if not client.paired:
        await client.close();raise ValueError('unpaired')
    return client


async def _optional_value(client,domain):
    try:return await asyncio.wait_for(client.get_value(domain=domain),3) or {}
    except Exception:return {}


async def _installed_apps(service):
    rows=await service.browse(attributes=['CFBundleDisplayName','CFBundleName','CFBundleShortVersionString'])
    apps=[dict(name=str(row.get('CFBundleDisplayName') or row.get('CFBundleName') or 'App')[:160],
               version=str(row.get('CFBundleShortVersionString') or '')[:40]) for row in rows[:1000]]
    return sorted(apps,key=lambda app:app['name'].casefold())


async def _device_info(client,device):
    values=client.all_values or {}
    # Lockdown values include identifiers and credentials: export an allowlist only.
    result=dict(name=str(values.get('DeviceName') or 'iPhone')[:120],model=str(values.get('ProductType') or 'iPhone')[:60],
                ios=str(values.get('ProductVersion') or '')[:30],transport=device.get('transport',''),battery=None,
                totalBytes=0,freeBytes=0,wifiEnabled=None)
    battery=await _optional_value(client,'com.apple.mobile.battery')
    if isinstance(battery.get('BatteryCurrentCapacity'),(float,int)):
        result['battery']=max(0,min(100,int(battery['BatteryCurrentCapacity'])))
    disk=await _optional_value(client,'com.apple.disk_usage')
    with suppress(TypeError,ValueError):
        result['totalBytes']=max(0,int(disk.get('TotalDiskCapacity',disk.get('TotalDataCapacity',0))))
        result['freeBytes']=max(0,min(result['totalBytes'],int(disk.get('TotalDataAvailable',0))))
    with suppress(Exception):result['wifiEnabled']=bool(await asyncio.wait_for(client.get_enable_wifi_connections(),3))
    return result


async def _safe_stat(afc,path):
    """Reject links at every component so AFC cannot escape its media root."""
    path=normalize_remote_path(path);parts=PurePosixPath(path).parts;stat=None
    for index in range(1,len(parts)+1):
        current=str(PurePosixPath(*parts[:index]));stat=await afc.stat(current)
        if stat.get('st_ifmt')=='S_IFLNK':raise ValueError('symlink_blocked')
        if index<len(parts) and stat.get('st_ifmt')!='S_IFDIR':raise ValueError('not_directory')
    return stat


async def _browse_files(afc,path,offset=0):
    stat=await _safe_stat(afc,path)
    if stat.get('st_ifmt')!='S_IFDIR':raise ValueError('not_directory')
    names=sorted((name for name in await afc.listdir(path) if isinstance(name,str) and name not in {'.','..'}
                  and '/' not in name and '\\' not in name),key=str.casefold)
    offset=max(0,min(100000,int(offset)));files=[]
    for name in names[offset:offset+MAX_ENTRIES]:
        try:
            child=normalize_remote_path(path.rstrip('/')+'/'+name);stat=await afc.stat(child)
            if stat.get('st_ifmt') not in {'S_IFDIR','S_IFREG'}:continue
            files.append(dict(name=name[:255],path=child,directory=stat['st_ifmt']=='S_IFDIR',size=max(0,int(stat.get('st_size',0)))))
        except (ValueError,OSError):continue
    files.sort(key=lambda row:(not row['directory'],row['name'].casefold()))
    return dict(ok=True,path=path,files=files,offset=offset,total=len(names))


async def _download_file(afc,path,prefix=None):
    stat=await _safe_stat(afc,path)
    if stat.get('st_ifmt')!='S_IFREG':raise ValueError('not_file')
    expected=int(stat.get('st_size',0))
    if expected<0 or expected>MAX_DOWNLOAD:raise ValueError('file_large')
    folder=data_dir()/'native-phone'/'downloads';folder.mkdir(parents=True,exist_ok=True)
    prefix=prefix if isinstance(prefix,str) and re.fullmatch('[a-f0-9]{32}',prefix) else uuid.uuid4().hex
    target=folder/(prefix+'-'+safe_download_name(path));partial=target.with_name(target.name+'.part');handle=None;received=0
    try:
        handle=await afc.fopen(path,'r')
        with partial.open('xb') as output:
            while received<expected:
                chunk=await afc.fread(handle,min(1024*1024,expected-received))
                if not chunk:raise OSError('incomplete_download')
                received+=len(chunk)
                if received>expected or received>MAX_DOWNLOAD:raise ValueError('file_large')
                output.write(chunk)
        partial.replace(target)
    finally:
        if handle is not None:
            with suppress(Exception):await afc.fclose(handle)
        with suppress(OSError):partial.unlink(missing_ok=True)
    return dict(ok=True,file=dict(id=uuid.uuid4().hex,name=PurePosixPath(path).name,size=received,path=str(target)))
