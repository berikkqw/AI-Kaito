"""Opt-in IMAP over TLS: headers only, read-only, no remote content or AI sharing."""
import email,imaplib,ssl,time
from email.header import decode_header,make_header
def read_headers(host,address,password,limit=30):
    if not host or any(c in host for c in '/:@\\') or not address or not password:raise ValueError('mail_configuration')
    client=imaplib.IMAP4_SSL(host,993,ssl_context=ssl.create_default_context(),timeout=12)
    try:
        client.login(address,password)
        status,_=client.select('INBOX',readonly=True)
        if status!='OK':raise ValueError('mail_configuration')
        status,unread=client.uid('search',None,'UNSEEN')
        unread_ids=set(unread[0].split()) if status=='OK' and unread and unread[0] else set()
        status,data=client.uid('search',None,'ALL')
        if status!='OK':raise ValueError('mail_configuration')
        rows=[];started=time.monotonic()
        for identifier in reversed((data[0] or b'').split()[-limit:]):
            if time.monotonic()-started>25:break
            status,body=client.uid('fetch',identifier,'(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])')
            raw=next((part[1] for part in body if isinstance(part,tuple)),b'')
            if status!='OK' or len(raw)>65536:continue
            message=email.message_from_bytes(raw)
            def header(name):
                try:return str(make_header(decode_header(message.get(name,''))))[:1000]
                except (UnicodeError,LookupError):return str(message.get(name,''))[:1000]
            rows.append(dict(id=identifier.decode(),sender=header('From'),subject=header('Subject'),date=header('Date'),unread=identifier in unread_ids))
        return {'rows':rows,'unread':len(unread_ids)}
    finally:
        try:client.logout()
        except Exception:pass
