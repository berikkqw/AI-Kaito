"""Supplement the incremental release with the existing Qt WebEngine view."""
from pathlib import Path
import filecmp
import shutil

def package(internal):
    root=Path(__file__).resolve().parents[1]
    for name in ('QtWebEngineWidgets.pyd','Qt6WebEngineWidgets.dll','Qt6QuickWidgets.dll'):
        source=root/'.deps/PySide6'/name
        target=Path(internal)/('PySide6/'+name if name.endswith('.pyd') else name)
        if target.exists() and filecmp.cmp(source,target,shallow=False):continue
        target.parent.mkdir(parents=True,exist_ok=True)
        target.unlink(missing_ok=True);shutil.copy2(source,target)
    return 3
