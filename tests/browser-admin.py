"""Edge end-to-end tests with synthetic worlds only; no Minecraft installation needed."""
import base64, json, re, subprocess, sys, threading, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reader'))
import test_reader as fixtures
from server import Service, Handler, make_server, APP
EXE=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
fixture=fixtures.ReaderTests();fixture.setUp();fixture.player();fixture.player(fixtures.P2)
second=fixtures.ReaderTests();second.setUp();second.player()
fixture.profile.joinpath('usercache.json').write_text(json.dumps([{'uuid':fixtures.P1,'name':'Teste Alice'},{'uuid':fixtures.P2,'name':'Teste Bruno'}]))
service=Service([(fixture.world,fixture.profile),(second.world,second.profile)],fixture.output)
backup=''
adminjs=r"""
(async()=>{const $=id=>document.getElementById(id),wait=async f=>{for(let i=0;i<200;i++){if(f())return;await new Promise(r=>setTimeout(r,50));}throw Error('Tempo esgotado');},check=(x,m)=>{if(!x)throw Error(m);};try{
await wait(()=>$('admin-world').options.length===2&&!$('admin-refresh').disabled);$('admin-refresh').click();await wait(()=>$('admin-player').options.length===2&&!$('admin-refresh').disabled);
check($('admin-party').textContent.includes('pikachu'),'Equipe');check($('admin-pc').textContent.includes('eevee'),'PC');check($('admin-summary').textContent.includes('Teste Alice'),'nickname');
$('admin-player').selectedIndex=1;$('admin-player').dispatchEvent(new Event('change'));check($('admin-summary').textContent.includes('Teste Bruno'),'Troca jogador');
$('admin-compare').checked=true;$('admin-compare').dispatchEvent(new Event('change'));check($('chart-table').textContent.includes('Teste Alice')&&$('chart-table').textContent.includes('Teste Bruno'),'Comparação');
$('admin-from').value='2099-01-01';$('admin-from').dispatchEvent(new Event('change'));check($('admin-export').disabled,'Período vazio');$('admin-from').value='';$('admin-from').dispatchEvent(new Event('change'));
let blob;const original=URL.createObjectURL;URL.createObjectURL=b=>{blob=b;return original(b);};$('admin-export').click();await wait(()=>blob);check(blob.type==='image/png'&&blob.size>1000,'PNG real');const bytes=new Uint8Array(await blob.arrayBuffer());check(bytes[0]===137&&bytes[1]===80,'Assinatura PNG');let binary='';bytes.forEach(b=>binary+=String.fromCharCode(b));const png=document.createElement('pre');png.id='png';png.hidden=true;png.textContent=btoa(binary);document.body.append(png);
let interval;const old=setInterval;window.setInterval=(f,ms)=>{interval=ms;return old(f,ms);};$('admin-auto').checked=true;$('admin-auto').dispatchEvent(new Event('change'));check(interval===300000,'Intervalo cinco minutos');$('admin-auto').checked=false;$('admin-auto').dispatchEvent(new Event('change'));
$('admin-world').selectedIndex=1;$('admin-world').dispatchEvent(new Event('change'));await wait(()=>!$('admin-refresh').disabled);$('admin-refresh').click();await wait(()=>$('admin-player').options.length===1&&!$('admin-refresh').disabled);check(!$('admin-summary').textContent.includes('Teste Bruno'),'Isolamento mundo');
check(document.documentElement.scrollWidth<=innerWidth,'Overflow horizontal '+[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth).map(e=>e.tagName+'#'+e.id+':'+e.getBoundingClientRect().right).slice(0,12).join(','));const result=document.createElement('pre');result.id='result';result.textContent='PASS painel: dois mundos, dois jogadores sintéticos, equipe, PC, comparação, período, PNG e intervalo opcional de cinco minutos';document.body.append(result);
}catch(e){const r=document.createElement('pre');r.id='result';r.textContent='FAIL '+e.message;document.body.append(r);}})();
"""
class TestHandler(Handler):
    def do_GET(self):
        path=self.path.split('?')[0]
        if path in ['/test-admin.html','/test-migration.html']:
            name='admin.html' if 'admin' in path else 'index.html'
            html=(APP/name).read_text(encoding='utf-8').replace('</body>','<script defer src="/test-script.js?'+name+'"></script></body>')
            return self.send(200,html.encode(),'text/html; charset=utf-8')
        if path=='/test-script.js':
            script=adminjs if 'admin.html' in self.path else migrationjs
            return self.send(200,script.encode(),'text/javascript; charset=utf-8')
        return super().do_GET()
server=make_server(service,0);server.RequestHandlerClass=TestHandler
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()

def run(url,profile):
    result=subprocess.run([str(EXE),'--headless=new','--no-first-run','--no-default-browser-check','--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--allow-file-access-from-files','--user-data-dir='+str(profile),'--virtual-time-budget=12000','--dump-dom',*(['--window-size=1280,1000','--screenshot='+str(APP/'tests/admin-panel-synthetic.png')] if '/test-admin.html' in url else []),url],capture_output=True,text=True,encoding='utf-8',timeout=45)
    match=re.search(r'<pre id="result">([\s\S]*?)</pre>',result.stdout)
    if not match or not match[1].startswith('PASS'):raise AssertionError(match[1] if match else result.stderr[-2000:])
    print(match[1]);return result.stdout
try:
    with tempfile.TemporaryDirectory() as tmp:
        profile=Path(tmp)/'browser'
        output=run('http://127.0.0.1:'+str(server.server_port)+'/test-admin.html',profile)
        png=re.search(r'<pre id="png"[^>]*>([^<]+)</pre>',output)[1]
        (APP/'tests/admin-chart-synthetic.png').write_bytes(base64.b64decode(png))
        filetest=APP/'tests/migration-file.html'
        filetest.write_text('''<!doctype html><meta charset="utf-8"><iframe src="../index.html"></iframe><pre id="result"></pre><pre id="backup"></pre><script>document.querySelector('iframe').onload=function(){try{const w=this.contentWindow;w.Toolkit.store.favorite('Migração sintética','/pokeedit 1 level=10',{slot:'1',level:'10'});document.getElementById('backup').textContent=btoa(unescape(encodeURIComponent(w.CobbleBackup.export(w.Toolkit.store.snapshot()))));document.getElementById('result').textContent='PASS origem file: exportação dos dados do index.html';}catch(e){document.getElementById('result').textContent='FAIL '+e.message;}}</script>''',encoding='utf-8')
        output=run(filetest.as_uri(),profile);backup=base64.b64decode(re.search(r'<pre id="backup">([^<]+)</pre>',output)[1]).decode()
        migrationjs=r"""(async()=>{const $=id=>document.getElementById(id);try{const backup=BACKUP;const dt=new DataTransfer();dt.items.add(new File([backup],'backup.json',{type:'application/json'}));$('backup-file').files=dt.files;await $('backup-file').onchange({target:$('backup-file')});if($('backup-import').disabled)throw Error($('backup-status').textContent);$('backup-import').click();if(!Toolkit.store.snapshot().favorites.some(f=>f.name==='Migração sintética'))throw Error('Favorito perdido');if(!Object.keys(localStorage).some(k=>k.includes(':migration:')))throw Error('Arquivo anterior não preservado');const r=document.createElement('pre');r.id='result';r.textContent='PASS migração file para HTTP: File input, prévia, confirmação, união e arquivo de segurança';document.body.append(r);}catch(e){const r=document.createElement('pre');r.id='result';r.textContent='FAIL '+e.message;document.body.append(r);}})();""".replace('BACKUP',json.dumps(backup))
        run('http://127.0.0.1:'+str(server.server_port)+'/test-migration.html',profile)
        migrationjs="const r=document.createElement('pre');r.id='result';r.textContent=Toolkit.store.snapshot().favorites.some(f=>f.name==='Migração sintética')?'PASS HTTP: dados persistem após fechar e reabrir Edge':'FAIL persistência';document.body.append(r);"
        run('http://127.0.0.1:'+str(server.server_port)+'/test-migration.html',profile)
        run(filetest.as_uri(),profile)
finally:
    if 'filetest' in locals():filetest.unlink(missing_ok=True)
    server.shutdown();server.server_close();fixture.tearDown();second.tearDown()

