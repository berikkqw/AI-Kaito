"""Report rendering/export and explicit SMTP delivery. No credentials in SQLite."""
import csv,html,io,json,re,smtplib,ssl
from email.message import EmailMessage
from pathlib import Path
from .academic_store import email_address

def smtp_config(data):
    host=str(data.get('host','')).strip();port=int(data.get('port',465));sender=email_address(data.get('sender',''));user=str(data.get('user','')).strip()
    if not re.fullmatch(r'[A-Za-z0-9.-]{1,253}',host) or port not in (465,587) or not user or any(c in user for c in '\r\n'):raise ValueError('smtp_invalid')
    return dict(host=host,port=port,sender=sender,user=user)

def send_mail(config,password,recipient,subject,body,attachment=None):
    cfg=smtp_config(config);recipient=email_address(recipient)
    if not password:raise ValueError('smtp_required')
    message=EmailMessage();message['From']=cfg['sender'];message['To']=recipient;message['Subject']=subject
    message.set_content(body)
    if attachment:message.add_attachment(attachment,maintype='application',subtype='json',filename='kaito-agent-report.json')
    context=ssl.create_default_context()
    client=smtplib.SMTP_SSL(cfg['host'],cfg['port'],timeout=20,context=context) if cfg['port']==465 else smtplib.SMTP(cfg['host'],cfg['port'],timeout=20)
    with client:
        if cfg['port']==587:client.ehlo();client.starttls(context=context);client.ehlo()
        client.login(cfg['user'],password)
        refused=client.send_message(message)
        if refused:raise ValueError('mail_failed')

def report_text(report):
    lines=['Kaito — AI agent comparison','Weighted normalized sum / Салмақталған нормаланған қосынды',
           'Price: USD / 1M input tokens; latency: seconds; quality: 0–100.',
           'Inputs are user-provided measurements, not verified current vendor prices.',
           'Weights: '+json.dumps(report['weights'],ensure_ascii=False),'']
    for r in report['rows']:lines.append(f"{r['name']}: {r['score']:.2f}/100 | price={r['price']} | latency={r['latency']} | quality={r['quality']}")
    lines+=['','Lower price/time and higher quality score better. Scores are relative to this dataset.',
            'Equal scores are ties; weights and unverified inputs can change the recommendation.']
    if report.get('ai'):lines+=['','AI recommendation ('+report.get('agent','')+'):',report['ai']]
    return '\n'.join(lines)

def export_report(report,path):
    path=Path(path);kind=path.suffix.lower()
    if kind not in ('.txt','.json','.csv','.html'):raise ValueError('export_format')
    if not path.parent.is_dir():raise ValueError('export_folder')
    if kind=='.json':content=json.dumps(report,ensure_ascii=False,indent=2)
    elif kind=='.txt':content=report_text(report)
    elif kind=='.html':
        bars=''.join('<div><strong>'+html.escape(r['name'])+'</strong> '+f"{r['score']:.2f}"+'<div style="background:#7d85e8;height:12px;width:'+str(r['score'])+'%"></div></div>' for r in report['rows'])
        content='<!doctype html><meta charset="utf-8"><title>Kaito report</title><style>body{max-width:900px;margin:40px auto;font:16px system-ui;padding:20px}pre{white-space:pre-wrap}strong{display:inline-block;min-width:180px}</style><h1>Kaito — AI agents</h1>'+bars+'<pre>'+html.escape(report_text(report))+'</pre>'
    else:
        out=io.StringIO(newline='');writer=csv.writer(out);writer.writerow(['Agent','USD/1M input tokens','Seconds','Quality 0-100','Score','Notes'])
        def safe(value):
            value=str(value)
            return "'"+value if value.lstrip().startswith(('=','+','-','@')) or value.startswith(('\t','\r','\n')) else value
        for r in report['rows']:writer.writerow([safe(r['name']),r['price'],r['latency'],r['quality'],r['score'],safe(r['notes'])])
        content=out.getvalue()
    path.write_text(content,encoding='utf-8-sig' if kind=='.csv' else 'utf-8');return str(path)
