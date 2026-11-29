"""Session scheduling; extraction and progress calculations remain in reader.py."""
from datetime import datetime,timezone
import json
from pathlib import Path
import threading
import time
import reader
from session_detection import Detector

LABELS={'closed':'Minecraft fechado','waiting':'Aguardando entrada em um mundo','identifying':'Identificando mundo','active':'Monitoramento ativo','saving':'Aguardando salvamento','world_closed':'Mundo fechado','failed':'Falha de leitura'}


def intervals(session,read):
    if type(session) is not int or not 1<=session<=3600 or type(read) is not int or not 1<=read<=86400:
        raise ValueError('Intervalos inteiros: sessão 1–3600 s; leitura 1–86400 s.')
    return session,read


def signature(world):
    """Only stat saved inputs already consumed by the reader; never scan region files."""
    world=Path(world);paths=[world/'level.dat']
    for directory in ['playerdata','stats','advancements','pokemon/playerpartystore','pokemon/pcstore','pokedex','cobblemonplayerdata']:
        root=world/directory
        if root.exists():
            paths.extend(p for p in root.rglob('*') if p.is_file() and p.suffix in ['.dat','.nbt','.json'])
    result=[]
    for p in sorted(paths):
        if not reader.inside(p,world):raise ValueError('Caminho externo ao mundo')
        try:s=p.stat();result.append((p.relative_to(world).as_posix(),s.st_size,s.st_mtime_ns))
        except FileNotFoundError:result.append((p.relative_to(world).as_posix(),None,None))
    return tuple(result)


class Monitor:
    def __init__(self,service,profiles,session_seconds=10,read_seconds=60,detector=None,clock=time.monotonic):
        self.service=service;self.profiles=[Path(p).resolve() for p in profiles]
        self.session_seconds,self.read_seconds=intervals(session_seconds,read_seconds)
        self.detector=detector or Detector(self.profiles);self.clock=clock
        self.guard=threading.RLock();self.stop_event=threading.Event();self.thread=None
        self.manual=None;self.current=None;self.last_world=None;self.session=None;self.state='identifying';self.reason=None
        self.last_detection=None;self.last_checked=None;self.final_result=None;self.next_read=0;self.pending=None;self.previous_signature=None
        self.reads=0;self.skipped=0
    def discover(self):
        for profile in self.profiles:
            for f in (profile/'saves').glob('*/level.dat'):
                if reader.inside(f,profile):self.service.register_world(f.parent,profile)
    def configure(self,session_seconds,read_seconds,manual):
        session_seconds,read_seconds=intervals(session_seconds,read_seconds)
        if manual is not None and manual not in self.service.worlds:raise ValueError('Selecione um mundo autorizado')
        value={'session_seconds':session_seconds,'read_seconds':read_seconds,'profiles':[str(p) for p in self.profiles]}
        with self.guard:
            self.service.update_settings(value)
            self.session_seconds=session_seconds;self.read_seconds=read_seconds;self.manual=manual;self.next_read=0
    def status(self):
        with self.guard:
            key=self.current or self.last_world;s=self.service.get(key) if key in self.service.worlds else {}
            stamp=s.get('last_success');age=None
            if stamp:
                try:age=(datetime.now(timezone.utc)-datetime.fromisoformat(stamp.replace('Z','+00:00'))).total_seconds()
                except (ValueError,TypeError):pass
            return {'state':self.state,'label':LABELS[self.state],'world':key,'world_name':self.service.worlds[key]['label'] if key in self.service.worlds else None,'active':self.current is not None and self.state not in ['identifying','failed'],'last_success':stamp,'last_detection':self.last_detection,'last_checked':self.last_checked,'stale':self.state!='active' or self.current is None or s.get('status')!='fresh' or age is None or age>self.read_seconds*2,'reason':self.reason,'manual':self.manual,'session_seconds':self.session_seconds,'read_seconds':self.read_seconds,'final_read':self.final_result,'reads':self.reads,'unchanged_checks':self.skipped}
    def read(self,key,final=False):
        try:
            result=self.service.refresh(key);self.reads+=1
            ok=result['status']=='fresh'
            if not ok:self.state='failed';self.reason='Arquivos incompletos ou indisponíveis; último snapshot válido preservado.'
            if final:self.final_result='success' if ok else 'failed'
            return ok
        except BlockingIOError:
            self.reason='Outra leitura em andamento; aguardando.'
            if final:self.final_result='busy'
            return False
    def finish(self):
        if self.current:
            key=self.current;self.current=None;self.last_world=key;self.read(key,final=True)
        self.session=None;self.pending=None;self.previous_signature=None
    def tick(self):
        with self.guard:
            now=self.clock();self.discover();obs=self.detector.observe(self.service.worlds,self.manual);self.last_detection=reader.now();self.reason=obs.get('reason')
            if not obs.get('conclusive'):
                self.state='identifying';return
            key=obs.get('world');identity=obs.get('session')
            changed=key!=self.current or key is not None and identity!=self.session
            ended=changed and self.current is not None
            if changed:
                self.finish();self.current=key;self.session=identity;self.next_read=0
                if key:self.last_world=key
            if key is None:
                self.state='world_closed' if ended else obs['state'];return
            if now<self.next_read:
                if self.state not in ['saving','failed']:self.state='active'
                return
            self.last_checked=reader.now()
            try:sig=signature(self.service.worlds[key]['path'])
            except (OSError,ValueError):self.state='failed';self.reason='Não foi possível consultar os arquivos salvos.';self.next_read=now+self.read_seconds;return
            if sig==self.previous_signature:
                self.skipped+=1;self.state='saving';self.reason='Nenhum salvamento novo observado; a data da leitura anterior foi mantida.';self.next_read=now+self.read_seconds;return
            if self.pending is None or self.pending[0]!=sig:
                self.pending=(sig,now);self.state='saving';return
            if now-self.pending[1]<1:self.state='saving';return
            if self.read(key):
                self.previous_signature=sig;self.state='active';self.reason=None
            self.pending=None;self.next_read=now+self.read_seconds
    def start(self):
        if self.thread and self.thread.is_alive():return
        self.stop_event.clear()
        def run():
            try:
                while not self.stop_event.is_set():
                    try:self.tick()
                    except Exception:
                        with self.guard:self.state='failed';self.reason='Monitoramento temporariamente indisponível; nova tentativa no próximo ciclo.'
                    self.stop_event.wait(self.session_seconds)
            finally:
                with self.guard:self.finish()
        self.thread=threading.Thread(target=run,name='Cobbleverse-session-monitor',daemon=True);self.thread.start()
    def stop(self):
        self.stop_event.set()
        if self.thread and self.thread is not threading.current_thread():self.thread.join(timeout=10)
        if not self.thread:
            with self.guard:self.finish()
