"""Loopback-only integration. Extraction, validation and persistence belong to reader.py."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import secrets
import sqlite3
import threading
import webbrowser
from urllib.parse import urlsplit, parse_qs, unquote
import reader
from images import ImageLibrary

APP=Path(__file__).resolve().parents[1]
METRICS=('captured_species_count','current_max_level','active_party_mean_level')

class Service:
    def __init__(self,worlds,state,images_default=None):
        self.worlds={};self.cache={};self.lock=threading.Lock();self.state=Path(state).resolve();self.token=secrets.token_urlsafe(32);self.settings_lock=threading.RLock()
        if reader.inside(self.state,APP):raise ValueError('Dados privados devem ficar fora da pasta pública do Toolkit')
        for world,profile in worlds:
            world=Path(world).resolve();profile=Path(profile).resolve()
            if reader.inside(self.state,profile) or reader.inside(self.state,world):raise ValueError('Estado deve ficar fora do Minecraft')
            key=reader.world_identity(world)
            self.worlds[key]={'path':world,'profile':profile,'label':world.name}
        self.images_default=Path(images_default or APP/'assets/pokemon').resolve()
        self.images=ImageLibrary(self.images_default)
        # Only reader exports, never Minecraft files, are consulted for previous state.
        for path in sorted(self.state.glob('snapshot-*.json')):
            try:
                if path.is_symlink() or path.stat().st_size>64*1024*1024:continue
                doc=reader.validate(json.loads(path.read_text(encoding='utf-8')));key=doc['world']['id']
                if key in self.worlds and self.acceptable(doc) and (key not in self.cache or self.cache[key]['snapshot']['finished_at']<doc['finished_at']):
                    self.cache[key]={'snapshot':doc,'preview':None,'last_success':doc['finished_at'],'last_attempt':None,'status':'saved','error':None}
            except (OSError,ValueError,KeyError,TypeError):continue
    def settings(self):
        try:
            path=self.state/'monitor-config.json'
            value=json.loads(path.read_text(encoding='utf-8')) if path.stat().st_size<=65536 else {}
            return value if isinstance(value,dict) else {}
        except (OSError,ValueError):return {}
    def update_settings(self,changes):
        with self.settings_lock:
            value=self.settings();value.update(changes)
            self.state.mkdir(parents=True,exist_ok=True)
            path=self.state/'monitor-config.json';temp=path.with_suffix('.tmp')
            temp.write_text(json.dumps(value),encoding='utf-8');temp.replace(path)
    def select_world(self,key):
        self.get(key)
        self.update_settings({'selected_world':key})
        return {'selected_world':key}
    def register_world(self,world,profile):
        world=Path(world).resolve();profile=Path(profile).resolve()
        if reader.inside(self.state,world) or reader.inside(self.state,profile):raise ValueError('Estado deve ficar fora do Minecraft')
        key=reader.world_identity(world)
        if key not in self.worlds:self.worlds[key]={'path':world,'profile':profile,'label':world.name}
        return key
    @staticmethod
    def acceptable(doc):
        return doc['consistency']['state']=='stable-files-non-atomic' and not doc['consistency'].get('discovery_errors') and doc['world']['minecraft_version']['status']=='available' and all(all(p[k]['status']=='available' for k in ['party','pc','pokedex']) for p in doc['players'].values())
    def get(self,key):
        if key not in self.worlds:raise ValueError('Mundo não autorizado nesta sessão')
        return self.cache.get(key,{'snapshot':None,'preview':None,'last_success':None,'last_attempt':None,'status':'unread','error':None})
    def refresh(self,key):
        self.get(key)
        if not self.lock.acquire(blocking=False):raise BlockingIOError('Uma leitura já está em andamento')
        previous=self.get(key);attempt=reader.now()
        try:
            w=self.worlds[key];doc=reader.validate(reader.snapshot(w['path'],w['profile']))
            previous_players=set((previous['snapshot'] or {}).get('players',{}))
            if not self.acceptable(doc) or not previous_players.issubset(doc['players']):
                self.cache[key]={**previous,'preview':doc if previous['snapshot'] is None else None,'status':'stale' if previous['snapshot'] else 'partial','last_attempt':attempt,'error':'Leitura incompleta ou alterada. O último snapshot válido foi preservado; os dados exibidos não foram atualizados.'}
            else:
                reader.save_snapshot(doc,self.state,[x[k] for x in list(self.worlds.values()) for k in ['path','profile']])
                self.cache[key]={'snapshot':doc,'preview':None,'last_success':doc['finished_at'],'last_attempt':attempt,'status':'fresh','error':None}
        except Exception as e:
            self.cache[key]={**previous,'status':'stale' if previous['snapshot'] else 'error','last_attempt':attempt,'error':type(e).__name__+': não foi possível concluir a leitura. Tente atualizar novamente ou selecione outro mundo.'}
            print('Leitura falhou:',type(e).__name__,str(e))
        finally:self.lock.release()
        return self.get(key)
    def history(self,key):
        state=self.get(key);doc=state['snapshot'];names={u:(p['nickname']['value'] or 'Sem nickname') for u,p in (doc or {}).get('players',{}).items()}
        rows=[];db=self.state/'progress.sqlite3'
        if db.is_file():
            con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
            try:
                for player,stamp,payload in con.execute('SELECT player,observed_at,payload FROM snapshots WHERE world=? ORDER BY observed_at',(key,)):
                    p=json.loads(payload);values={}
                    for metric in METRICS:
                        m=p.get('indicators',{}).get(metric,{})
                        values[metric]=m.get('value') if m.get('status')=='available' and type(m.get('value')) in [int,float] else None
                    rows.append({'player':player,'nickname':names.get(player,'Sem nickname'),'observed_at':stamp,'values':values})
            finally:con.close()
        return {'rows':rows,'updated_at':state['last_success']}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    @property
    def service(self):return self.server.service
    def send(self,status,body,kind='application/json; charset=utf-8'):
        data=json.dumps(body,ensure_ascii=True,allow_nan=False).encode() if kind.startswith('application/json') else body
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.end_headers();self.wfile.write(data)
    def allowed(self,auth=True):
        origin='http://127.0.0.1:'+str(self.server.server_port)
        if self.headers.get('Host')!='127.0.0.1:'+str(self.server.server_port):self.send(403,{'error':'Host inválido'});return False
        if self.headers.get('Origin') not in [None,origin] or self.headers.get('Sec-Fetch-Site')=='cross-site':self.send(403,{'error':'Origem inválida'});return False
        if auth and not secrets.compare_digest(self.headers.get('X-Toolkit-Token',''),self.service.token):self.send(403,{'error':'Sessão local necessária'});return False
        return True
    def do_GET(self):
        parts=urlsplit(self.path);path=unquote(parts.path)
        if not self.allowed(auth=path.startswith('/api/') and path!='/api/session'):return
        try:
            if path=='/api/session':return self.send(200,{'token':self.service.token,'selected_world':self.service.settings().get('selected_world'),'worlds':[{'id':key,'name':w['label']} for key,w in list(self.service.worlds.items())]})
            if path=='/api/images':return self.send(200,self.service.images.report or self.service.images.scan())
            if path.startswith('/images/'):
                if not secrets.compare_digest(parse_qs(parts.query).get('token',[''])[0],self.service.token):return self.send(403,{'error':'Sessão necessária'})
                data,kind=self.service.images.get(path.removeprefix('/images/'));return self.send(200,data,kind)
            if path=='/api/monitor':return self.send(200,self.server.monitor.status() if getattr(self.server,'monitor',None) else {'state':'disabled'})
            if path in ['/api/state','/api/history']:
                key=parse_qs(parts.query).get('world',[''])[0];return self.send(200,self.service.get(key) if path=='/api/state' else self.service.history(key))
            if path.startswith('/api/'):return self.send(404,{'error':'Rota desconhecida'})
            rel=path.lstrip('/') or 'index.html';file=(APP/rel).resolve()
            valid=rel in ['index.html','admin.html'] or rel.startswith(('js/','css/','assets/')) and file.suffix in ['.js','.css','.svg','.png']
            if not valid or not reader.inside(file,APP) or not file.is_file():return self.send(404,{'error':'Arquivo não publicado'})
            kind={'html':'text/html; charset=utf-8','js':'text/javascript; charset=utf-8','css':'text/css; charset=utf-8','svg':'image/svg+xml','png':'image/png'}[file.suffix[1:]]
            return self.send(200,file.read_bytes(),kind)
        except (ValueError,KeyError,sqlite3.Error,OSError):self.send(400,{'error':'Consulta indisponível ou mundo inválido'})
    def do_POST(self):
        if not self.allowed():return
        if self.headers.get('Origin')!='http://127.0.0.1:'+str(self.server.server_port) or self.headers.get('Content-Type')!='application/json':return self.send(403,{'error':'Origem e JSON obrigatórios'})
        if self.path not in ['/api/refresh','/api/monitor','/api/shutdown','/api/selection','/api/images/refresh']:return self.send(404,{'error':'Rota desconhecida'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=2048:raise ValueError()
            body=json.loads(self.rfile.read(size))
            if self.path=='/api/images/refresh':return self.send(200,self.service.images.scan())
            if self.path=='/api/selection':return self.send(200,self.service.select_world(body['world']))
            if self.path=='/api/shutdown':
                self.send(200,{'stopping':True})
                threading.Thread(target=self.server.shutdown,daemon=True).start();return
            if self.path=='/api/monitor':
                monitor=getattr(self.server,'monitor',None)
                if monitor is None:raise ValueError('Monitor indisponível')
                monitor.configure(body['session_seconds'],body['read_seconds'],body.get('manual'))
                return self.send(200,monitor.status())
            result=self.service.refresh(body['world']);self.send(200,result)
        except BlockingIOError:self.send(409,{'error':'Leitura já em andamento; aguarde.'})
        except (ValueError,KeyError,TypeError,OSError):self.send(400,{'error':'Mundo ou pedido inválido'})

def make_server(service,port=8765):
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler);server.daemon_threads=True;server.service=service;return server

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--world',type=Path);parser.add_argument('--images-root',type=Path);parser.add_argument('--profile',type=Path);parser.add_argument('--state-dir',type=Path);parser.add_argument('--port',type=int,default=8765);parser.add_argument('--choose',action='store_true');parser.add_argument('--no-browser',action='store_true');parser.add_argument('--session-seconds',type=int);parser.add_argument('--read-seconds',type=int);args=parser.parse_args()
    if args.choose and not args.world:
        import tkinter as tk
        from tkinter import filedialog
        root=tk.Tk();root.withdraw();chosen=filedialog.askdirectory(title='Selecione um mundo salvo (somente leitura)');root.destroy()
        if not chosen:return
        args.world=Path(chosen)
    base=Path(os.getenv('APPDATA',''))/'ModrinthApp/profiles'
    previous=APP.parent/'reader-private'
    state=args.state_dir or (previous if (previous/'progress.sqlite3').exists() else Path(os.getenv('LOCALAPPDATA',str(Path.home()))) / 'CobbleverseToolkit/data')
    settings={}
    try:
        path=state/'monitor-config.json'
        if path.stat().st_size<=65536:settings=json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError):pass
    if not isinstance(settings,dict):settings={}
    if not isinstance(settings.get('profiles',[]),list):settings['profiles']=[]
    from session_monitor import intervals
    try:intervals(settings.get('session_seconds',10),settings.get('read_seconds',60))
    except ValueError:settings.pop('session_seconds',None);settings.pop('read_seconds',None)
    profiles=[args.profile.resolve()] if args.profile else []
    if args.world:
        profile=args.profile or (args.world.parent.parent if args.world.parent.name=='saves' else args.world.parent)
        profiles=[profile.resolve()]
    if not profiles:
        profiles=[Path(p).resolve() for p in settings.get('profiles',[]) if isinstance(p,str) and Path(p).is_dir()]
    if not profiles:
        profiles=[p.resolve() for p in base.glob('*') if p.is_dir() and 'cobbleverse' in p.name.lower() and any((p/'mods').glob('Cobblemon-*.jar'))]
    worlds=[(f.parent,profile) for profile in profiles for f in (profile/'saves').glob('*/level.dat') if reader.inside(f,profile)]
    if args.world and (args.world/'level.dat').is_file():worlds=[(args.world,profiles[0])]+[(w,p) for w,p in worlds if w.resolve()!=args.world.resolve()]
    from session_monitor import Monitor
    service=Service(worlds,state,args.images_root)
    monitor=Monitor(service,profiles,args.session_seconds if args.session_seconds is not None else settings.get('session_seconds',10),args.read_seconds if args.read_seconds is not None else settings.get('read_seconds',60))
    server=make_server(service,args.port);server.monitor=monitor
    url='http://127.0.0.1:'+str(server.server_port)+'/admin.html'
    print('Painel:',url,'\nDados privados:',state,'\nCtrl+C encerra o serviço. Não feche este terminal enquanto usar o painel.')
    if not args.no_browser:webbrowser.open(url)
    monitor.start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:monitor.stop();server.server_close()

if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as e:raise SystemExit('Não foi possível iniciar: '+str(e)+'. Se a porta estiver ocupada, encerre a outra instância.')
