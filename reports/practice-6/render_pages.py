from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image, ImageOps, ImageDraw
root=Path(__file__).resolve().parent/'rendered'
pdf=pdfium.PdfDocument(str(root/'report.pdf'))
thumbs=[]
for i in range(len(pdf)):
    page=pdf[i];image=page.render(scale=1.8).to_pil().convert('RGB')
    image.save(root/f'page-{i+1}.png')
    tile=Image.new('RGB',(330,460),'#e5e7eb');small=image.copy();small.thumbnail((310,420));tile.paste(small,((330-small.width)//2,22));ImageDraw.Draw(tile).text((12,440),str(i+1),fill='black');thumbs.append(tile)
sheet=Image.new('RGB',(330*4,460*((len(thumbs)+3)//4)),'white')
for i,tile in enumerate(thumbs):sheet.paste(tile,((i%4)*330,(i//4)*460))
sheet.save(root/'contact.png')
print('Rendered page images:',len(pdf))
