"""Manual HTTPS release checks with a pinned RSA/SHA-256 signing key."""
import base64
import hashlib
import hmac
import json
import re
import urllib.request
from urllib.parse import urlparse


def verify_manifest(envelope:dict,modulus_hex:str,exponent=65537):
    modulus=int(modulus_hex,16)
    if not 2048<=modulus.bit_length()<=4096 or exponent!=65537:raise ValueError('invalid_release_key')
    payload=envelope['payload']
    data=json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    signature=base64.b64decode(envelope['signature'],validate=True)
    width=(modulus.bit_length()+7)//8
    integer=int.from_bytes(signature,'big')
    if len(signature)!=width or integer>=modulus:raise ValueError('invalid_release_signature')
    digest_info=bytes.fromhex('3031300d060960864801650304020105000420')+hashlib.sha256(data).digest()
    expected=b'\x00\x01'+b'\xff'*(width-len(digest_info)-3)+b'\x00'+digest_info
    actual=pow(integer,exponent,modulus).to_bytes(width,'big')
    if not hmac.compare_digest(actual,expected):raise ValueError('invalid_release_signature')
    url=urlparse(payload.get('url',''))
    if url.scheme!='https' or not url.netloc or url.username or url.password:raise ValueError('invalid_release_url')
    if not re.fullmatch(r'[0-9a-fA-F]{64}',payload.get('sha256','')):raise ValueError('invalid_release_digest')
    if not re.fullmatch(r'\d+\.\d+\.\d+',payload.get('version','')):raise ValueError('invalid_release_version')
    return payload


def check(url,key):
    if not url or not key:raise ValueError('updates_unconfigured')
    parsed=urlparse(url)
    if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password:raise ValueError('invalid_release_url')
    class HTTPSRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,request,fp,code,message,headers,newurl):
            if urlparse(newurl).scheme!='https':raise ValueError('insecure_redirect')
            return super().redirect_request(request,fp,code,message,headers,newurl)
    with urllib.request.build_opener(HTTPSRedirect()).open(url,timeout=8) as response:
        content=response.read(65537)
    if len(content)>65536:raise ValueError('manifest_too_large')
    return verify_manifest(json.loads(content),key)
