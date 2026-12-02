"""Copy wheel-supplied notices into the local distributable, without guessing licenses."""
import importlib.metadata as metadata
import json,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT/'.builddeps')]
target=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'dist/companion-043/DoAI/licenses'
target.mkdir(parents=True,exist_ok=True)
rows=[]
for distribution in metadata.distributions(path=[str(ROOT/'.deps')]):
    name=distribution.metadata.get('Name','unknown')
    license_name=distribution.metadata.get('License-Expression') or distribution.metadata.get('License') or 'See supplied notices'
    rows.append({'name':name,'version':distribution.version,'license':license_name})
    for file in distribution.files or []:
        if any('license' in part.lower() or 'notice' in part.lower() or part.lower()=='copying' for part in file.parts):
            source=Path(distribution.locate_file(file))
            if source.is_file() and source.suffix.lower() not in ('.dll','.pyd','.pyc'):
                destination=target/name/Path(*file.parts)
                destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,destination)
(target/'inventory.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print('Collected supplied notices for',len(rows),'installed dependency distributions')

# The native iPhone helper deliberately carries isolated dependencies, so its
# exact versions and supplied license texts are recorded separately.
iphone=ROOT/'.iphone-deps'
if iphone.is_dir():
    phone_target=target/'iphone-runtime';phone_target.mkdir(parents=True,exist_ok=True)
    phone_rows=[]
    for distribution in metadata.distributions(path=[str(iphone)]):
        name=distribution.metadata.get('Name','unknown')
        phone_rows.append(dict(name=name,version=distribution.version,license=distribution.metadata.get('License-Expression') or distribution.metadata.get('License') or 'See supplied notices'))
        for file in distribution.files or []:
            if '..' in file.parts:continue
            if any('license' in part.lower() or 'notice' in part.lower() or part.lower()=='copying' for part in file.parts):
                source=Path(distribution.locate_file(file))
                if source.is_file() and source.suffix.lower() not in ('.dll','.pyd','.pyc'):
                    destination=phone_target/name/Path(*file.parts)
                    destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,destination)
    (phone_target/'inventory.json').write_text(json.dumps(phone_rows,ensure_ascii=False,indent=2),encoding='utf-8')
    provenance=ROOT/'third_party/iphone-runtime'
    if provenance.is_dir():shutil.copytree(provenance,phone_target/'provenance',dirs_exist_ok=True)
    print('Collected native iPhone notices for',len(phone_rows),'isolated distributions')

brands=ROOT/'third_party/lobe-icons'
if brands.exists():shutil.copytree(brands,target/'lobe-icons',dirs_exist_ok=True)

reference=ROOT/'third_party/coucou/LICENSE'
if reference.exists():
    (target/'coucou').mkdir(exist_ok=True)
    shutil.copyfile(reference,target/'coucou/LICENSE')

kazakh=ROOT/'third_party/vosk-kazakh'
if kazakh.exists():shutil.copytree(kazakh,target/'vosk-kazakh',dirs_exist_ok=True)
multilingual=ROOT/'third_party/whisper-small'
if multilingual.exists():shutil.copytree(multilingual,target/'whisper-small',dirs_exist_ok=True)

gowa=ROOT/'third_party/gowa'
if gowa.exists():shutil.copytree(gowa,target/'gowa',dirs_exist_ok=True)

jarvis=target/'openjarvis'
jarvis.mkdir(exist_ok=True)
for name in ('LICENSE','UPSTREAM.json'):
    shutil.copyfile(ROOT/'doai/vendor/openjarvis'/name,jarvis/name)
shutil.copyfile(ROOT/'docs/OPENJARVIS.md',jarvis/'INTEGRATION.md')
