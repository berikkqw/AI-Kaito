import ast,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
keys=set()
for path in (root/'doai/qml').glob('*.qml'):
    keys.update(re.findall(r'\btr\("([^"{}]+)"\)',path.read_text(encoding='utf-8')))
tree=ast.parse((root/'doai/island.py').read_text(encoding='utf-8'))
for node in ast.walk(tree):
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='text' and node.args and isinstance(node.args[0],ast.Constant):keys.add(node.args[0].value)
for language in ('en','kk','ru'):
    catalog=json.loads((root/'doai/i18n'/f'{language}.json').read_text(encoding='utf-8'))
    missing=sorted(keys-set(catalog))
    print(language,missing)
