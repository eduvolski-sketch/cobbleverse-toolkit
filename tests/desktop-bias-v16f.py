"""Real WebView2 decodes temporary geometric fixtures added after EXE startup."""
import sys,json,tempfile,subprocess,socket,time,struct,zlib
from pathlib import Path
APP=Path(__file__).resolve().parents[1];EXE=Path(sys.argv[1]).resolve()
def png(color):
 def chunk(k,b):return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',2,3,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+bytes(color)*2)*3))+chunk(b'IEND',b'')
files=[('normal/0704 Goomy.png',(0,170,95)),('shiny/0704 Goomy.png',(230,190,40)),('normal/0102 Exeggcute.png',(50,50,50)),('normal/Exeggcute Alola Bias.png',(180,95,210))]
paths=[EXE.parent/'assets/pokemon'/name for name,_ in files]
assert not any(p.exists() for p in paths),'Never overwrite existing files'
sys.path.insert(0,str(APP/'reader'))
import test_reader as fixture_module
from audit_real import hashes
fixture=fixture_module.ReaderTests();fixture.setUp();fixture.player()
mons=[{**fixture_module.mon('cobblemon:goomy',16),'FormId':'hisuibias'},{**fixture_module.mon('cobblemon:goomy',22,'cccccccc-cccc-4ccc-8ccc-cccccccccccc'),'Shiny':1,'FormId':'hisuibias'},{**fixture_module.mon('cobblemon:exeggcute',28,'dddddddd-dddd-4ddd-8ddd-dddddddddddd'),'FormId':'alolabias'}]
fixture.write('pokemon/playerpartystore/11/'+fixture_module.P1+'.dat',{'SlotCount':6,**{'Slot'+str(i):m for i,m in enumerate(mons)}})
fixture.write('pokemon/pcstore/11/'+fixture_module.P1+'.dat',{'BoxCount':1,'Box0':{'Slot'+str(i):m for i,m in enumerate(mons)}})
before=hashes(fixture.profile)
owned=[]
with tempfile.TemporaryDirectory(prefix='images-v16f-',dir=None) as tmp:
 root=Path(tmp);print(str(root),flush=True);state=root/'state';evidence=root/'result.json';proc=None
 with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 try:
  proc=subprocess.Popen([str(EXE),'--test-root',str(state),'--test-profile',str(fixture.profile),'--test-port',str(port),'--smoke-mode','bias','--smoke-result',str(evidence)])
  for _ in range(600):
   try:
    d=json.loads(evidence.read_text(encoding='utf-8'))
    if d.get('error'):raise AssertionError(d['error'])
    if d.get('images_waiting'):break
   except (FileNotFoundError,json.JSONDecodeError):pass
   if proc.poll() is not None:raise AssertionError('EXE exit '+str(proc.returncode)+' '+str(d if evidence.exists() else 'no evidence'))
   time.sleep(.1)
  else:raise TimeoutError('WebView ready')
  for path,(_,color) in zip(paths,files):path.write_bytes(png(color));owned.append(path)
  (state/'images-ready').write_text('ready')
  for _ in range(500):
   d=json.loads(evidence.read_text(encoding='utf-8'))
   if d.get('specific_waiting'):break
   if d.get('error') or proc.poll() is not None:raise AssertionError(d)
   time.sleep(.1)
  else:raise TimeoutError('specific stage')
  specific=EXE.parent/'assets/pokemon/normal/Goomy Hisui Bias.png';assert not specific.exists();specific.write_bytes(png((60,90,200)));owned.append(specific)
  (state/'images-specific-ready').write_text('ready')
  proc.wait(timeout=90);d=json.loads(evidence.read_text(encoding='utf-8'));assert not d.get('error'),d
  allrows={}
  for name,count in [('bias-party',3),('bias-pc',3),('bias-dex-base',1),('bias-dex-specific',1),('bias-party-specific',3)]:
   rows=json.loads(d['images_'+name]);assert len(rows)==count and all(r['width']==2 and r['height']==3 and r['src'].startswith('/images/') for r in rows),(name,rows)
   allrows[name]=rows
   (APP/('tests/v16f-images-'+name+'.png')).write_bytes((state/('images-'+name+'.png')).read_bytes())
  for section in ['bias-party','bias-pc']:
   rows=allrows[section];assert rows[0]['query']['form']=='hisuibias' and rows[1]['query']['form']=='hisuibias'
   assert 'Dragão' in rows[0]['types'] and 'Dragão' in rows[1]['types']
   assert rows[0]['title'].startswith('Representação aproximada') and rows[1]['title'].startswith('Representação aproximada')
   assert rows[0]['src']!=rows[1]['src'] and rows[2]['title']==''
  assert allrows['bias-dex-base'][0]['title'].startswith('Representação aproximada')
  assert allrows['bias-dex-specific'][0]['title']=='' and allrows['bias-dex-specific'][0]['src']!=allrows['bias-dex-base'][0]['src']
  assert allrows['bias-party-specific'][0]['title']=='' and allrows['bias-party-specific'][1]['src']==allrows['bias-party'][1]['src']
  assert d['closed_cleanly'] and d['backend_stopped'] and d['owned_webview_processes_remaining']==0,d
  assert before==hashes(fixture.profile)
  result={'passed':True,'actual_executable':True,'renderer':'WebView2','added_after_startup':True,'bias_fallback_specific_priority_types_and_shiny':True,'decoded_dimensions':[2,3],'fixtures':'temporary colored rectangles; no Pokemon art','clean_shutdown':True,'synthetic_minecraft_files_unchanged':True,'views':allrows}
  (APP/'tests/images-desktop-v1.6F.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
 finally:
  if proc and proc.poll() is None:proc.kill();proc.wait()
  for path in owned:path.unlink()
  fixture.tearDown()


