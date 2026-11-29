"""Image integration with temporary codec fixtures, not Pokemon artwork."""
import sys,tempfile,json,base64,threading,re,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reader'))
from server import Service,Handler,make_server,APP
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);default=root/'default';custom=root/'custom';state=root/'state'
 for folder in [default,custom]:
  for mode in ['normal','shiny']:(folder/mode).mkdir(parents=True)
 service=Service([],state,default)
 script=r"""(async()=>{const wait=async f=>{for(let i=0;i<300;i++){if(f())return;await new Promise(r=>setTimeout(r,30));}throw Error('Timeout');},check=(v,m)=>{if(!v)throw Error(m);};try{
 await wait(()=>window.PokemonImages&&window.Toolkit);Toolkit.navigate('settings');await PokemonImages.refresh();const session=await(await fetch('/api/session')).json();const headers={'Content-Type':'application/json','X-Toolkit-Token':session.token};const post=async(p,b)=>(await fetch(p,{method:'POST',headers,body:JSON.stringify(b)})).json();
 const canvas=document.createElement('canvas');canvas.width=2;canvas.height=3;canvas.getContext('2d').fillRect(0,0,2,3);
 for(const [name,type]of [['normal/0025 PIKACHU final.PNG','image/png'],['shiny/0025.WEBP','image/webp'],['normal/render Alolan Raichu.JPG','image/jpeg'],['normal/Mr. Mime.JPEG','image/jpeg']]){const data=canvas.toDataURL(type);check(data.startsWith('data:'+type),'Codec '+type);await post('/fixture-write',{name,data:data.split(',')[1]});}
 await PokemonImages.refresh(true);check(document.getElementById('images-counts').textContent.includes('3 imagens normais'),'Normais');check(document.getElementById('images-counts').textContent.includes('1 shiny'),'Shiny');
 const normal=PokemonImages.create('cobblemon:pikachu','normal',false),shiny=PokemonImages.create('pikachu','normal',true),regional=PokemonImages.create('raichu','alolan',false);for(const img of [normal,shiny,regional]){img.loading='eager';document.getElementById('image-settings').append(img);}await wait(()=>[normal,shiny,regional].every(i=>i.complete&&i.naturalWidth===2));check(normal.src!==shiny.src,'Shiny separado');check(getComputedStyle(normal).objectFit==='contain','Proporção');
 const absent=PokemonImages.create('raichu','normal',true);check(absent.getAttribute('src').includes('placeholder'),'Ausência não usa variante errada');
 Toolkit.navigate('pokedex');await wait(()=>document.querySelector('.dex-card .pokemon-image'));check(document.querySelector('.dex-card .pokemon-image').loading==='lazy','Lazy loading');Toolkit.navigate('settings');
 await post('/fixture-invalid',{});await PokemonImages.refresh(true);check(document.getElementById('images-issues').textContent.includes('inválido'),'Arquivo inválido diagnosticado');const corrupt=PokemonImages.create('ditto','',false);corrupt.loading='eager';document.getElementById('image-settings').append(corrupt);await wait(()=>document.getElementById('images-issues').textContent.includes('decodificar'));check(corrupt.getAttribute('src').includes('placeholder'),'Falha de decode mantém fallback');
 await post('/fixture-duplicate',{});await PokemonImages.refresh(true);check(document.getElementById('images-issues').textContent.includes('Mais de um'),'Ambiguidade');check(normal.getAttribute('src').includes('placeholder'),'Ambiguidade usa fallback');
 const r=document.createElement('pre');r.id='result';r.textContent='PASS PNG WEBP JPG JPEG; normal/shiny; regional; atualização após início; ausência; inválido; ambíguo; Pokédex lazy; proporção';document.body.append(r);
 }catch(e){const r=document.createElement('pre');r.id='result';r.textContent='FAIL '+e.message;document.body.append(r);}})();"""
 class TestHandler(Handler):
  def do_GET(self):
   if self.path=='/test.html':return self.send(200,(APP/'index.html').read_text(encoding='utf-8').replace('</body>','<script src="/image-test.js"></script></body>').encode(),'text/html; charset=utf-8')
   if self.path=='/image-test.js':return self.send(200,script.encode(),'text/javascript; charset=utf-8')
   return super().do_GET()
  def do_POST(self):
   if self.path.startswith('/fixture-'):
    body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
    if self.path=='/fixture-write':
     assert body['name'] in ['normal/0025 PIKACHU final.PNG','shiny/0025.WEBP','normal/render Alolan Raichu.JPG','normal/Mr. Mime.JPEG'];(default/body['name']).write_bytes(base64.b64decode(body['data']))
    elif self.path=='/fixture-invalid':
     (default/'normal/eevee.png').write_bytes(b'invalid');data=(default/'normal/0025 PIKACHU final.PNG').read_bytes();(default/'normal/ditto.png').write_bytes(data[:33]+data[-12:])
    elif self.path=='/fixture-duplicate':(default/'normal/25.png').write_bytes((default/'normal/0025 PIKACHU final.PNG').read_bytes())
    return self.send(200,{'ok':True})
   return super().do_POST()
 server=make_server(service,0);server.RequestHandlerClass=TestHandler;threading.Thread(target=server.serve_forever,daemon=True).start()
 try:
  args=['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','--headless=new','--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--user-data-dir='+str(root/'browser'),'--virtual-time-budget=20000','--dump-dom','http://127.0.0.1:'+str(server.server_port)+'/test.html']
  p=subprocess.run(args,capture_output=True,text=True,encoding='utf-8',timeout=40);match=re.search(r'<pre id="result"[^>]*>(.*?)</pre>',p.stdout,re.S);assert match and match[1].startswith('PASS'),match[1] if match else p.stderr[-500:];print(match[1]);(APP/'tests/images-browser-v1.6F.json').write_text(json.dumps({'passed':True,'checks':match[1],'offline_external_hosts_blocked':True,'images':'temporary 2x3 codec fixtures only; no Pokemon art distributed'},indent=2))
 finally:server.shutdown();server.server_close()
