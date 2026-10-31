"""Native phone tests use synthetic SDK responses; no real phone contents."""
import asyncio
import json
from pathlib import Path
import threading
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from doai.services import iphone_native as phone


@pytest.mark.parametrize('path',['../secret','/DCIM/../secret','/DCIM\\secret','/DCIM/x:stream','/DCIM/x\x00.jpg'])
def test_remote_path_rejects_traversal_and_windows_escapes(path):
    with pytest.raises(ValueError):phone.normalize_remote_path(path)


def test_safe_download_name_preserves_media_and_quarantines_executables():
    assert phone.safe_download_name('/DCIM/Photo.JPG').endswith('Photo.JPG')
    assert phone.safe_download_name('/Downloads/start.exe').endswith('start.exe.download')
    assert phone.safe_download_name('/Downloads/start.lnk').endswith('.download')
    assert phone.safe_download_name('/Downloads/page.html').endswith('.download')
    assert phone.safe_download_name('/Downloads/NUL.txt').split('-')[0]!='NUL'


@pytest.mark.parametrize('address',['8.8.8.8','127.0.0.1','::1','0.0.0.0','https://192.168.1.2','example.com','224.0.0.1'])
def test_manual_address_only_local_numeric_hosts(address):
    with pytest.raises(ValueError):phone.private_address(address)


def test_hotspot_and_wifi_addresses_are_accepted():
    assert phone.private_address('172.20.10.1')=='172.20.10.1'
    assert phone.private_address('192.168.1.10')=='192.168.1.10'


def test_discovery_never_pairs_or_reads_media():
    async def adverts(timeout):
        yield SimpleNamespace(port=62078,addresses=[SimpleNamespace(full_ip='192.168.1.5')])
        yield SimpleNamespace(port=62078,addresses=[SimpleNamespace(full_ip='192.168.1.5')])
        yield SimpleNamespace(port=62078,addresses=[SimpleNamespace(full_ip='8.8.8.8')])
    sdk={'mux':SimpleNamespace(list_devices=AsyncMock(return_value=[SimpleNamespace(serial='testdevice123',connection_type='USB')])),
         'bonjour':SimpleNamespace(iter_browse_mobdev2=adverts)}
    result=asyncio.run(phone._discover(sdk))
    assert result['ok'] and result['appleService']
    assert [d['transport'] for d in result['devices']]==['USB','Wi-Fi']
    assert all('pair_record' not in d for d in result['devices'])


def test_discovery_reports_missing_apple_service_without_throwing():
    async def adverts(timeout):
        if False:yield
    sdk={'mux':SimpleNamespace(list_devices=AsyncMock(side_effect=ConnectionError())),
         'bonjour':SimpleNamespace(iter_browse_mobdev2=adverts)}
    assert asyncio.run(phone._discover(sdk))==dict(ok=True,devices=[],appleService=False)


def client(paired=True):
    return SimpleNamespace(paired=paired,udid='testdevice123',close=AsyncMock())


def test_existing_usb_trust_is_used_without_autopair():
    current=client();create=AsyncMock(return_value=current)
    result=asyncio.run(phone._open_device({'lockdown':SimpleNamespace(create_using_usbmux=create)},dict(transport='USB',serial='testdevice123')))
    assert result is current
    assert create.call_args.kwargs['autopair'] is False
    assert create.call_args.kwargs['connection_type']=='USB'


def test_new_pair_only_explicit_usb():
    create=AsyncMock(return_value=client());sdk={'lockdown':SimpleNamespace(create_using_usbmux=create)}
    asyncio.run(phone._open_device(sdk,dict(transport='USB',serial='testdevice123'),pair=True))
    assert create.call_args.kwargs['autopair'] is True
    with pytest.raises(ValueError,match='usb_required'):
        asyncio.run(phone._open_device(sdk,dict(transport='Wi-Fi',host='192.168.1.1'),pair=True))


def test_unpaired_connection_is_closed_not_silently_trusted():
    current=client(False)
    with pytest.raises(ValueError,match='unpaired'):
        asyncio.run(phone._open_device({'lockdown':SimpleNamespace(create_using_usbmux=AsyncMock(return_value=current))},dict(transport='USB',serial='testdevice123')))
    current.close.assert_awaited_once()


def test_network_uses_only_the_identified_devices_existing_trust():
    trusted=client(False);record={'HostID':'SYNTHETIC-NOT-A-CREDENTIAL'}
    trusted._initialize=AsyncMock()
    async def validate():trusted.paired=True;return True
    trusted.validate_pairing=AsyncMock(side_effect=validate)
    create=AsyncMock(return_value=SimpleNamespace(close=AsyncMock()));get=AsyncMock(return_value=record)
    sdk={'lockdown':SimpleNamespace(ServiceConnection=SimpleNamespace(create_using_tcp=create),TcpLockdownClient=lambda *args,**kwargs:trusted),
         'records':SimpleNamespace(get_preferred_pair_record=get,generate_host_id=lambda:'synthetic-host')}
    result=asyncio.run(phone._open_device(sdk,dict(transport='Wi-Fi',host='172.20.10.1')))
    assert result is trusted and trusted.pair_record is record
    get.assert_awaited_once();assert get.call_args.args[0]=='testdevice123'
    trusted._initialize.assert_awaited_once();trusted.validate_pairing.assert_awaited_once()
    trusted.close.assert_not_awaited()


@pytest.mark.parametrize('host',['fd00::123','fe80::123%7','172.20.10.1'])
def test_tcp_never_looks_up_pair_records_by_ip_or_pairs_unknown_device(host):
    probe=client(False);probe._initialize=AsyncMock();probe.validate_pairing=AsyncMock()
    get=AsyncMock(return_value=None)
    sdk={'lockdown':SimpleNamespace(ServiceConnection=SimpleNamespace(create_using_tcp=AsyncMock()),TcpLockdownClient=lambda *args,**kwargs:probe),
         'records':SimpleNamespace(get_preferred_pair_record=get,generate_host_id=lambda:'synthetic-host')}
    with pytest.raises(ValueError,match='unpaired'):asyncio.run(phone._open_device(sdk,dict(transport='Wi-Fi',host=host)))
    assert get.call_args.args[0]=='testdevice123'
    probe.validate_pairing.assert_not_awaited();probe.close.assert_awaited_once()


def test_device_overview_never_exports_identifier_or_pair_record():
    current=client();current.all_values=dict(DeviceName='Test iPhone',ProductType='iPhoneXX',ProductVersion='26',UniqueDeviceID='private',WiFiAddress='private',PairRecord={'HostPrivateKey':'private'})
    current.get_value=AsyncMock(return_value={});current.get_enable_wifi_connections=AsyncMock(return_value=True)
    result=asyncio.run(phone._device_info(current,dict(transport='USB')))
    assert result['name']=='Test iPhone' and result['wifiEnabled']
    assert 'private' not in json.dumps(result)


def test_installed_apps_request_only_name_and_version_without_app_data():
    service=SimpleNamespace(browse=AsyncMock(return_value=[dict(CFBundleDisplayName='Notes',CFBundleShortVersionString='1.2',Container='private',ApplicationDSID='private')]))
    result=asyncio.run(phone._installed_apps(service))
    assert result==[dict(name='Notes',version='1.2')]
    assert service.browse.call_args.kwargs==dict(attributes=['CFBundleDisplayName','CFBundleName','CFBundleShortVersionString'])


class Afc:
    def __init__(self,kind='S_IFREG',size=4,chunk=b'test',fail=False):
        self.kind=kind;self.size=size;self.chunk=chunk;self.fail=fail;self.reads=0;self.closed=False;self.opened=False
    async def stat(self,path):return dict(st_ifmt='S_IFDIR' if path in {'/','/DCIM'} else self.kind,st_size=self.size)
    async def fopen(self,path,mode):self.opened=True;assert mode=='r';return 1
    async def fread(self,handle,size):
        self.reads+=1
        if self.fail:raise OSError('synthetic interruption')
        return self.chunk[:size]
    async def fclose(self,handle):self.closed=True


def test_symlink_in_any_parent_component_is_refused():
    afc=Afc()
    afc.stat=AsyncMock(side_effect=[dict(st_ifmt='S_IFDIR'),dict(st_ifmt='S_IFLNK')])
    with pytest.raises(ValueError,match='symlink_blocked'):asyncio.run(phone._safe_stat(afc,'/link/photo.jpg'))
    assert afc.stat.await_count==2


def test_large_or_nonregular_file_is_not_opened():
    afc=Afc(size=phone.MAX_DOWNLOAD+1)
    with pytest.raises(ValueError,match='file_large'):asyncio.run(phone._download_file(afc,'/DCIM/test.jpg'))
    assert not afc.opened
    afc=Afc(kind='S_IFLNK')
    with pytest.raises(ValueError,match='symlink_blocked'):asyncio.run(phone._download_file(afc,'/DCIM/link'))
    assert not afc.opened


def test_selected_download_is_streamed_and_saved_without_opening():
    afc=Afc();result=asyncio.run(phone._download_file(afc,'/DCIM/test.jpg'))
    assert Path(result['file']['path']).read_bytes()==b'test'
    assert afc.closed and result['file']['size']==4
    assert not list(Path(result['file']['path']).parent.glob('*.part'))


def test_failed_download_removes_partial_and_closes_phone_handle():
    afc=Afc(fail=True)
    with pytest.raises(OSError):asyncio.run(phone._download_file(afc,'/DCIM/test.jpg'))
    assert afc.closed and not list((phone.data_dir()/'native-phone'/'downloads').iterdir())


def test_empty_read_never_marks_incomplete_download_complete():
    afc=Afc(chunk=b'')
    with pytest.raises(OSError):asyncio.run(phone._download_file(afc,'/DCIM/test.jpg'))
    assert not list((phone.data_dir()/'native-phone'/'downloads').iterdir())


def test_directory_paging_filters_links_and_traversal():
    afc=Afc();afc.listdir=AsyncMock(return_value=['../escape','folder','link','image.jpg'])
    async def stat(path):return dict(st_ifmt='S_IFLNK' if path.endswith('/link') else 'S_IFDIR' if path in {'/','/folder'} else 'S_IFREG',st_size=5)
    afc.stat=stat
    result=asyncio.run(phone._browse_files(afc,'/'))
    assert [r['name'] for r in result['files']]==['folder','image.jpg']
    afc.listdir=AsyncMock(return_value=['a%04d.jpg'%n for n in range(405)])
    result=asyncio.run(phone._browse_files(afc,'/',400))
    assert len(result['files'])==5 and result['total']==405 and result['offset']==400


def test_qobject_idle_does_not_start_discovery_and_rejects_stale_results(qt_app):
    calls=[];service=phone.IPhoneNative(runner=lambda *args:calls.append(args))
    qt_app.processEvents();assert not calls and not service.poll.isActive()
    old=service.generation;service.disconnect()
    service._completed(old,'connect',dict(ok=True,info=dict(name='stale')))
    assert service.state['status']=='idle' and service.state['info']=={}
    service.stop()


def test_no_devices_and_errors_have_honest_state(qt_app):
    service=phone.IPhoneNative()
    service._completed(0,'discover',dict(ok=True,devices=[],appleService=True))
    assert service.state['error']=='device_missing' and not service.state['connected']
    service._completed(0,'discover',dict(ok=True,devices=[],appleService=False))
    assert service.state['error']=='apple_service_unavailable'
    service._completed(0,'connect',dict(ok=False,error='unpaired'))
    assert service.state['status']=='trust' and not service.poll.isActive()
    service.stop()


def test_disconnect_cancels_owned_work_and_stale_download_result(qt_app):
    entered=threading.Event();finished=threading.Event()
    def run(payload,cancelled,timeout):
        entered.set();cancelled.wait(2);finished.set();return dict(ok=True,info=dict(name='stale'))
    service=phone.IPhoneNative(runner=run);service._run('connect')
    assert entered.wait(1);service.disconnect();assert finished.wait(1)
    qt_app.processEvents();assert service.state['status']=='idle' and not service.state['info']


def test_cancelled_child_removes_only_its_partial_download(monkeypatch):
    cancelled=threading.Event();folder=phone.data_dir()/'native-phone'/'downloads';folder.mkdir(parents=True)
    keep=folder/'unrelated.part';keep.write_bytes(b'keep')
    class Process:
        dead=False
        def __init__(self,args,**kwargs):
            request=json.loads(Path(args[-2]).read_text(encoding='utf-8'))
            (folder/(request['downloadPrefix']+'-file.jpg.part')).write_bytes(b'partial')
            cancelled.set()
        def poll(self):return 1 if self.dead else None
        def kill(self):self.dead=True
        def wait(self,timeout):return 1
    monkeypatch.setattr(phone.subprocess,'Popen',Process)
    with pytest.raises(InterruptedError):phone.execute_helper(dict(operation='download'),cancelled)
    assert list(folder.iterdir())==[keep]
    assert not list((phone.data_dir()/'native-phone'/'jobs').iterdir())


def test_download_requires_selected_current_list_entry(qt_app):
    service=phone.IPhoneNative();service.status='connected';calls=[]
    service._run=lambda *args,**kwargs:calls.append(args)
    service.download('/DCIM/not-selected.jpg');assert not calls
    service.files=[dict(path='/DCIM/chosen.jpg',directory=False)]
    service.download('/DCIM/chosen.jpg');assert calls[0][0]=='download'
    service.stop()
