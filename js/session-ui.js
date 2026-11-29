(function(){'use strict';const $=id=>document.getElementById(id);let token='',timer=null,stopped=false,last=null,following=false,internal=false,seen='';
 async function api(path,body){const r=await fetch(path,{method:body?'POST':'GET',cache:'no-store',headers:{'X-Toolkit-Token':token,...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined});const value=await r.json();if(!r.ok)throw Error(value.error||'Serviço indisponível');return value;}
 function showWorld(){if(last?.world&&[...$('admin-world').options].some(x=>x.value===last.world)) {internal=true;$('admin-world').value=last.world;$('admin-world').dispatchEvent(new Event('change'));internal=false;}}
 $('admin-world').addEventListener('change',()=>{if(!internal)following=false;});
 async function poll(){try{const s=await api('/api/session');token=s.token;for(const world of s.worlds){for(const id of ['admin-world','session-manual'])if(![...$(id).options].some(o=>o.value===world.id))$(id).add(new Option(world.name,world.id));}last=await api('/api/monitor');if(last.state==='disabled'){$('session-status').textContent='Monitoramento indisponível nesta instância do serviço.';return;}
 $('session-status').textContent=last.label+(last.world_name?' · '+last.world_name:'');$('session-time').textContent='Última atualização bem-sucedida: '+(last.last_success?new Date(last.last_success).toLocaleString('pt-BR'):'nenhuma')+(last.stale?' · Dados anteriores; não apresentados como atuais.':'')+(last.reason?' · '+last.reason:'')+(last.final_read&&last.final_read!=='success'?' · Leitura final não concluída: '+last.final_read:'');
 if(!seen){$('session-interval').value=last.session_seconds;$('session-read-interval').value=last.read_seconds;$('session-manual').value=last.manual||'';}
 if(following&&last.active&&last.world!==$('admin-world').value)showWorld();
 const signature=last.world+'|'+last.last_success;if(signature!==seen&&last.world===$('admin-world').value)window.dispatchEvent(new Event('toolkit-monitor-refresh'));seen=signature;
 }catch(error){$('session-status').textContent='Falha de leitura · serviço local indisponível';$('session-time').textContent='O último dado exibido não foi atualizado.';}
 finally{if(!stopped)timer=setTimeout(poll,10000);}}
 $('session-show').onclick=()=>{following=true;showWorld();};
 $('session-save').onclick=async()=>{try{last=await api('/api/monitor',{session_seconds:Number($('session-interval').value),read_seconds:Number($('session-read-interval').value),manual:$('session-manual').value||null});$('session-message').textContent='Configuração salva. A seleção manual vale somente nesta execução; será verificada no próximo ciclo.';}catch(e){$('session-message').textContent=e.message;}};
 $('session-stop').onclick=async()=>{try{await api('/api/shutdown',{});stopped=true;clearTimeout(timer);$('admin-auto').checked=false;$('admin-auto').dispatchEvent(new Event('change'));$('session-status').textContent='Encerrando serviço e tentando leitura final. As ferramentas file:// permanecem independentes.';}catch(e){$('session-message').textContent=e.message;}};
 window.addEventListener('pagehide',()=>{stopped=true;clearTimeout(timer);});
 window.addEventListener('pageshow',e=>{if(e.persisted&&location.protocol!=='file:'){stopped=false;poll();}});
 if(location.protocol==='file:'){$('session-status').textContent='Monitoramento disponível pelo CobbleverseToolkit.exe.';for(const id of ['session-save','session-stop','session-show'])$(id).disabled=true;return;}poll();
})();
