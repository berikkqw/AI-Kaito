"""Rasterize Word-exported PDFs and write page coverage plus visual contact sheets."""
from pathlib import Path
import json
import pypdfium2 as pdf
from pypdf import PdfReader
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];base=ROOT/'.test-data/report2026/render'
summary={}
for file in base.glob('*.pdf'):
 name='berik' if 'Берік' in file.name else 'ermek';out=base/name;out.mkdir(exist_ok=True)
 doc=pdf.PdfDocument(str(file));reader=PdfReader(file)
 text=[p.extract_text() or '' for p in reader.pages]
 (out/'pages.txt').write_text('\n\n'.join(f'PAGE {i+1}\n{t}' for i,t in enumerate(text)),encoding='utf-8')
 appendix=next((i+1 for i,t in enumerate(text) if 'А қосымшасы' in t and 'Суреттер 2026' in t),None)
 summary[name]=dict(pages=len(doc),appendix_page=appendix,main_pages=appendix-1 if appendix else None,short_pages=[i+1 for i,t in enumerate(text) if len(t.strip())<70])
 for i,page in enumerate(doc):
  im=page.render(scale=1.6).to_pil();im.save(out/f'page-{i+1}.png')
 for start in range(0,len(doc),8):
  sheet=Image.new('RGB',(1200,1720),'#b7b7b7');draw=ImageDraw.Draw(sheet)
  for j in range(start,min(start+8,len(doc))):
   im=Image.open(out/f'page-{j+1}.png');im.thumbnail((590,405));x=(j-start)%2*600;y=(j-start)//2*430;sheet.paste(im,(x,y+20));draw.text((x+5,y+3),f'{name} page {j+1}',fill='black')
  sheet.save(out/f'grid-{start//8+1}.png')
print(json.dumps(summary,ensure_ascii=False,indent=2))
(base/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
