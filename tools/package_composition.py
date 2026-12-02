"""Copy small WinRT projection tables/interop binaries for incremental releases."""
from pathlib import Path
import shutil
import filecmp

ROOT=Path(__file__).resolve().parents[1]
def package(destination):
    source_root=ROOT/'.deps'
    sources=[]
    for folder in ('ui','system','foundation/numerics','graphics/effects'):
        sources.extend((source_root/'winrt/windows'/folder).rglob('*.pywinrt'))
    for name in ('_winrt_windows_ui_composition_interop','_winrt_windows_system_interop'):
        sources.extend((source_root/'winrt').glob(name+'*.pyd'))
    if len(sources)<8:
        raise RuntimeError('Install the composition dependencies before packaging')
    for source in sources:
        target=destination/source.relative_to(source_root)
        if target.exists() and filecmp.cmp(source,target,shallow=False):continue
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():target.unlink()  # Never mutate another hardlinked release.
        shutil.copy2(source,target)
    return len(sources)

if __name__=='__main__':
    print('Packaged',package(ROOT/'dist/companion-048/DoAI/_internal'),'composition resources')
