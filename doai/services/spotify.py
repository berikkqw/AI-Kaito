"""Spotify PKCE and Web API. Tokens never enter the QML state or logs."""
import base64,hashlib,json,secrets,time,threading,re,urllib.request,urllib.error
from urllib.parse import urlencode,urlparse,parse_qs
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from ..config import data_dir

REDIRECT='http://127.0.0.1:43821/callback'
SCOPES='streaming user-read-email user-read-private user-read-playback-state user-modify-playback-state user-library-read playlist-read-private'
class SpotifyError(ValueError):pass
class SpotifyClient:
    def __init__(self,client_id=''):
        self.client_id=client_id;self.access='';self.expires=0;self.verifier='';self.state='';self.deadline=0;self.server=None;self.lock=threading.RLock()
    def configured(self):return bool(re.fullmatch(r'[a-fA-F0-9]{32}',self.client_id))
    def request(self,url,data=None,method=None,token=''):
        body=urlencode(data).encode() if url.startswith('https://accounts.spotify.com/') and data is not None else json.dumps(data).encode() if data is not None else None
        headers={'Content-Type':'application/x-www-form-urlencoded' if url.startswith('https://accounts.spotify.com/') else 'application/json'}
        if token:headers['Authorization']='Bearer '+token
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        try:
            with urllib.request.build_opener(NoRedirect()).open(urllib.request.Request(url,data=body,headers=headers,method=method),timeout=15) as response:
                raw=response.read(2000001)
                if len(raw)>2000000:raise SpotifyError('response_too_large')
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            raise SpotifyError({401:'login_required',403:'premium_or_app_access_required',404:'device_not_ready',429:'rate_limited'}.get(e.code,'connection_error')) from None
        except (OSError,json.JSONDecodeError):raise SpotifyError('connection_error') from None
    def begin(self,complete):
        if not self.configured():raise SpotifyError('app_not_configured')
        self.close();self.verifier=secrets.token_urlsafe(48);self.state=secrets.token_urlsafe(32);self.deadline=time.monotonic()+600
        client=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                if self.headers.get('Host')!='127.0.0.1:43821' or urlparse(self.path).path!='/callback':self.send_error(404);return
                try:client.finish(REDIRECT+'?'+urlparse(self.path).query);message=b'Spotify connected. Return to Do AI.';complete('')
                except SpotifyError as e:message=b'Connection failed. Return to Do AI and retry.';complete(str(e))
                self.send_response(200);self.send_header('Content-Type','text/plain');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(message)));self.end_headers();self.wfile.write(message)
        try:self.server=ThreadingHTTPServer(('127.0.0.1',43821),Handler)
        except OSError:raise SpotifyError('port_busy') from None
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
        challenge=base64.urlsafe_b64encode(hashlib.sha256(self.verifier.encode()).digest()).decode().rstrip('=')
        return 'https://accounts.spotify.com/authorize?'+urlencode(dict(client_id=self.client_id,response_type='code',redirect_uri=REDIRECT,scope=SCOPES,code_challenge_method='S256',code_challenge=challenge,state=self.state))
    def finish(self,url):
        with self.lock:
            parsed=urlparse(url);query=parse_qs(parsed.query)
            if parsed.scheme!='http' or parsed.netloc!='127.0.0.1:43821' or parsed.path!='/callback' or not self.state or time.monotonic()>self.deadline or not secrets.compare_digest(query.get('state',[''])[0],self.state):raise SpotifyError('invalid_callback')
            code=query.get('code',[''])[0]
            if not code or len(code)>4096:raise SpotifyError('login_cancelled')
            self.state=''
            result=self.request('https://accounts.spotify.com/api/token',dict(grant_type='authorization_code',code=code,redirect_uri=REDIRECT,client_id=self.client_id,code_verifier=self.verifier))
            self.store(result);self.verifier=''
    def store(self,result):
        import keyring
        if not isinstance(result.get('access_token'),str):raise SpotifyError('login_required')
        self.access=result['access_token'];self.expires=time.monotonic()+max(0,int(result.get('expires_in',3600))-60)
        if result.get('refresh_token'):keyring.set_password('DoAI.Spotify',self.client_id,result['refresh_token'])
    def token(self):
        with self.lock:
            if self.access and time.monotonic()<self.expires:return self.access
            import keyring
            refresh=keyring.get_password('DoAI.Spotify',self.client_id) if self.configured() else None
            if not refresh:raise SpotifyError('login_required')
            self.store(self.request('https://accounts.spotify.com/api/token',dict(grant_type='refresh_token',refresh_token=refresh,client_id=self.client_id)))
            return self.access
    def api(self,path,data=None,method=None):
        if not path.startswith('/') or '://' in path:raise SpotifyError('invalid_request')
        return self.request('https://api.spotify.com/v1'+path,data,method,self.token())
    def search(self,query):
        if not query.strip():return []
        rows=self.api('/search?'+urlencode(dict(q=query[:200],type='track',limit=10))).get('tracks',{}).get('items',[])
        return [track(row) for row in rows if row]
    def liked_tracks(self):
        items=self.api('/me/tracks?limit=50').get('items',[])
        return [track(item['track']) for item in items if item.get('track') and not item['track'].get('is_local')]

    def play_liked(self,device):
        if not device:raise SpotifyError('device_not_ready')
        tracks=[t for t in self.liked_tracks() if re.fullmatch(r'spotify:track:[A-Za-z0-9]{22}',t['uri'] or '')]
        if not tracks:raise SpotifyError('command_no_music')
        self.api('/me/player/play?'+urlencode({'device_id':device}),{'uris':[t['uri'] for t in tracks]},'PUT')
        return tracks[0]['title']

    def play(self,uri='',device=''):
        if uri and not re.fullmatch(r'spotify:track:[A-Za-z0-9]{22}',uri):raise SpotifyError('invalid_track')
        if not device:raise SpotifyError('device_not_ready')
        return self.api('/me/player/play?'+urlencode({'device_id':device}),{'uris':[uri]} if uri else {},'PUT')
    def close(self):
        server=self.server;self.server=None
        if server:threading.Thread(target=lambda:(server.shutdown(),server.server_close()),daemon=True).start()
    def logout(self):
        import keyring
        self.close();self.access='';self.expires=0;self.state=''
        try:keyring.delete_password('DoAI.Spotify',self.client_id)
        except keyring.errors.PasswordDeleteError:pass

def track(row):
    images=row.get('album',{}).get('images',[]);cover=images[-1].get('url','') if images else ''
    if urlparse(cover).scheme!='https':cover=''
    return dict(id=row.get('id',''),uri=row.get('uri',''),title=row.get('name',''),artist=', '.join(a.get('name','') for a in row.get('artists',[])),cover=cover,duration=row.get('duration_ms',0)/1000)
