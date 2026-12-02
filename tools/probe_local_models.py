import json,urllib.request,time
for name in ('qwen3:4b','qwen3:4b-local'):
 show=json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:11434/api/show',data=json.dumps({'model':name}).encode(),headers={'Content-Type':'application/json'})))
 print(name,'PARAMS',show.get('parameters',''), 'TEMPLATE',show.get('template','')[-1400:],flush=True)
 payload={'model':name,'messages':[{'role':'system','content':'Сен Do AI атты қазақша сөйлейтін көмекшісің. Қысқа жауап бер. Тек дайын жауапты жаз. /no_think'},{'role':'user','content':'Сәлем! Өзіңді бір сөйлеммен таныстыр. /no_think'}], 'think':False,'stream':False,'keep_alive':'2m','options':{'num_ctx':4096,'num_predict':128}}
 start=time.monotonic();r=json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:11434/api/chat',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'}),timeout=180));print('RESULT',name,round(time.monotonic()-start,1),r.get('message'),r.get('prompt_eval_count'),flush=True)
