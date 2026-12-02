import sys,os,time,base64
from pathlib import Path
from threading import Event
sys.path[:0]=[str(Path('.deps').resolve()),str(Path('.').resolve())]
os.environ['DOAI_DATA_DIR']=str(Path('.test-data/vision-live').resolve())
from PIL import Image,ImageDraw,ImageFont
from doai.config import Config
from doai.ai.ollama_provider import OllamaProvider
im=Image.new('RGB',(900,560),'#f4f6fa');d=ImageDraw.Draw(im)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',36);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',28)
d.rounded_rectangle((35,30,865,530),radius=24,fill='white',outline='#cad3e0',width=2)
d.text((70,60),'DO AI - VISION TEST',font=font,fill='#25344a')
d.text((70,140),'Verification code: K7M482',font=font,fill='#25344a')
d.text((70,205),'Total: 42',font=font,fill='#25344a')
d.text((70,270),'Status: READY',font=font,fill='#25344a')
d.rectangle((70,350,220,460),fill='#2563eb');d.ellipse((300,350,410,460),fill='#ef4444')
d.text((470,375),'Synthetic test image',font=small,fill='#617187')
path=Path('artifacts/vision-test.png');im.save(path)
p=OllamaProvider(Config(name='Do AI',language='kk',share_personal_context=False))
print(p.check(vision=True),flush=True)
start=time.monotonic();answer=p.reply('Суреттегі Verification code және Total мәндерін дәл жаз. Қазақша қысқа жауап бер.',[{'type':'image','source':{'type':'base64','media_type':'image/png','data':base64.b64encode(path.read_bytes()).decode()}}],lambda *a: (_ for _ in ()).throw(AssertionError('No actions during vision')),Event())
print('ANSWER:',answer,flush=True);print('SECONDS:',round(time.monotonic()-start,1),flush=True)
assert 'K7M482' in answer and '42' in answer,'Vision OCR did not match synthetic test'
