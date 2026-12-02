import json,urllib.request,time
payload=json.dumps({'model':'qwen3.5:2b','stream':True}).encode()
request=urllib.request.Request('http://127.0.0.1:11434/api/pull',data=payload,headers={'Content-Type':'application/json'})
last={};started=time.monotonic()
with urllib.request.urlopen(request,timeout=180) as response:
 for line in response:
  item=json.loads(line)
  if item.get('error'):raise RuntimeError(item['error'])
  status=item.get('status','')
  if item.get('total'):
   percent=int(100*item.get('completed',0)/item['total'])
   bucket=percent//10
   if last.get(status)!=bucket:
    print(status,percent,'%',flush=True);last[status]=bucket
  elif status not in last:
   print(status,flush=True);last[status]=0
print('Download completed in',round(time.monotonic()-started),'seconds',flush=True)
