"""Export the selected answer locally; unique destinations, no overwrite."""
from pathlib import Path
import re,uuid,csv
from ..config import data_dir

def export_answer(text,kind,folder=None):
    if kind not in ('txt','md','docx','pdf','xlsx','pptx'):raise ValueError('invalid_format')
    text=str(text)[:100000]
    if not text.strip():raise ValueError('empty_answer')
    root=Path(folder) if folder else data_dir()/'exports';root.mkdir(parents=True,exist_ok=True)
    path=root/('Kaito-'+uuid.uuid4().hex[:10]+'.'+kind)
    if kind in ('txt','md'):path.write_text(text,encoding='utf-8')
    elif kind=='docx':
        from docx import Document
        doc=Document()
        for line in text.splitlines():
            if line.startswith('#'):doc.add_heading(line.lstrip('# '),min(3,len(line)-len(line.lstrip('#'))))
            else:doc.add_paragraph(line)
        doc.save(str(path))
    elif kind=='xlsx':
        from openpyxl import Workbook
        book=Workbook();sheet=book.active;sheet.title='Kaito'
        for line in text.splitlines():
            cells=line.strip('|').split('|') if '|' in line else [line]
            sheet.append(["'"+s if s.lstrip().startswith(('=','+','-','@')) else s for s in cells])
        sheet.column_dimensions['A'].width=80;book.save(path)
    elif kind=='pptx':
        from pptx import Presentation
        deck=Presentation();lines=text.splitlines();chunks=[lines[i:i+8] for i in range(0,len(lines),8)][:40]
        for n,chunk in enumerate(chunks):
            slide=deck.slides.add_slide(deck.slide_layouts[1]);slide.shapes.title.text='Kaito · '+str(n+1);slide.placeholders[1].text='\n'.join(chunk)
        deck.save(path)
    elif kind=='pdf':
        from PySide6.QtGui import QTextDocument,QPageSize
        from PySide6.QtPrintSupport import QPrinter
        printer=QPrinter(QPrinter.HighResolution);printer.setOutputFormat(QPrinter.PdfFormat);printer.setOutputFileName(str(path));printer.setPageSize(QPageSize(QPageSize.A4))
        doc=QTextDocument();doc.setPlainText(text);doc.print_(printer)
    return str(path)
