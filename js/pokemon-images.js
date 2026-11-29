(function(root){'use strict';
 const normalize=v=>String(v??'').replace(/^.*:/,'').replace(/♀/g,'-f').replace(/♂/g,'-m').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]/g,'');
 function resolver(species){
  const aliases=new Map(),forms=new Map();function add(map,key,id){if(!key)return;if(!map.has(key))map.set(key,new Set());map.get(key).add(id);}
  for(const s of species){for(const a of [s.id,s.name,String(s.number)])add(aliases,normalize(a),s.id);const map=new Map();for(const f of s.forms||[]){const id=normalize(f.name);for(const a of [f.name,...(f.aspects?.length===1?f.aspects:[])])add(map,normalize(a),id);}forms.set(s.id,map);}
  function speciesId(value){let key=normalize(value);if(/^\d+$/.test(key))key=String(Number(key));const ids=aliases.get(key);return ids?.size===1?[...ids][0]:null;}
  function formId(id,value){if(value===null||value===undefined)return null;const key=normalize(value);if(['','normal','standard','base'].includes(key))return '';const ids=forms.get(id)?.get(key);return ids?.size===1?[...ids][0]:null;}
  const speciesRows=new Map(species.map(s=>[s.id,s]));
  function formInfo(value,form){const id=speciesId(value),key=id&&formId(id,form);return key?speciesRows.get(id)?.forms?.find(f=>normalize(f.name)===key)||null:null;}
  function regionalBias(value,form){const f=formInfo(value,form);return !!f && (f.aspects||[]).some(a=>/^region-bias-(alola|galar|hisui|paldea)$/.test(a)&&normalize(f.name)===a.split('-').pop()+'bias');}
  function types(value,form){const id=speciesId(value);if(!id)return [];const key=formId(id,form),f=formInfo(id,form);return key===''?speciesRows.get(id).types||[]:f?[f.primaryType,f.secondaryType].filter(Boolean):[];}
  // Match the longest species names before assigning forms; Mew must not steal Mewtwo.
  const names=new Map();for(const row of species)for(const name of [row.id,row.name])add(names,normalize(name),row.id);
  const formWords={alola:['alola','alolan'],galar:['galar','galarian'],hisui:['hisui','hisuian'],paldea:['paldea','paldean'],gmax:['gmax','gigantamax']};
  for(const map of forms.values())for(const [canonical,words]of Object.entries(formWords)){const ids=map.get(canonical);if(ids)for(const word of words)for(const id of ids)add(map,word,id);}
  function occurrences(text,words){const found=[];for(const [word,ids]of words){let from=0,at;while(word&&(at=text.indexOf(word,from))!==-1){found.push({word,ids,start:at,end:at+word.length});from=at+1;}}return found.filter(a=>!found.some(b=>b.word.length>a.word.length&&b.start<=a.start&&b.end>=a.end));}
  function identify(stem,shiny){
   if(typeof shiny!=='boolean')return null;
   const raw=String(stem).replace(/\.(png|webp|jpe?g)$/i,''),text=normalize(raw),hits=occurrences(text,names);
   let id,rest=text;
   if(hits.length){const ids=new Set(hits.flatMap(h=>[...h.ids]));if(ids.size!==1)return null;id=[...ids][0];for(const hit of [...hits].sort((a,b)=>b.start-a.start))rest=rest.slice(0,hit.start)+rest.slice(hit.end);}
   else {const parts=raw.split('--');id=speciesId(parts[0]);if(!id)return null;rest=parts.length===2?normalize(parts[1]):'';if(parts.length>2)return null;}
   const map=forms.get(id),formHits=occurrences(rest,map||new Map()),matches=new Set(formHits.flatMap(h=>[...h.ids]));
   if(matches.size>1)return null;
   // Known regional/mega labels may not silently turn into a base-form picture.
   for(const [canonical,words]of Object.entries(formWords))if(words.some(w=>rest.includes(w))&&!map?.has(canonical)&&![...matches].some(f=>regionalBias(id,f)&&formInfo(id,f).aspects.includes('region-bias-'+canonical)))return null;
   if(rest.includes('bias')&&![...matches].some(f=>regionalBias(id,f)))return null;
   if(rest.includes('mega')&&!formHits.some(h=>h.word.includes('mega')))return null;
   const form=matches.size?[...matches][0]:'';
   // Keep explicit V1.6D form declarations strict, while accepting free text elsewhere.
   const legacy=raw.split('--');if(legacy.length===2&&speciesId(legacy[0])===id&&!/^\d+$/.test(normalize(legacy[0]))&&!form&&formId(id,legacy[1])===null)return null;
   return [id,form,shiny?'shiny':'normal'].join('|');
  }
  function index(entries){const groups=new Map(),issues=[];for(const e of entries){const key=identify(e.stem,e.shiny);if(!key){issues.push({file:e.file,reason:'Espécie ou forma não reconhecida/ambígua.'});continue;}if(!groups.has(key))groups.set(key,[]);groups.get(key).push(e);}const map=new Map(),ambiguous=new Set();let normal=0,shiny=0;for(const [key,files]of groups){if(files.length!==1){ambiguous.add(key);for(const e of files)issues.push({file:e.file,reason:'Mais de um arquivo corresponde à mesma espécie, forma e condição.'});continue;}map.set(key,files[0]);files[0].shiny?shiny++:normal++;}return {map,issues,normal,shiny,ambiguous};}
  function lookup(catalog,species,form,shiny){const id=speciesId(species);if(!id||typeof shiny!=='boolean')return null;const f=formId(id,form);if(f===null)return null;const condition=shiny?'shiny':'normal',key=[id,f,condition].join('|'),exact=catalog.map.get(key);if(exact)return exact;if(catalog.ambiguous?.has(key)||!regionalBias(id,f))return null;const base=catalog.map.get([id,'',condition].join('|'));return base?{...base,approximate:true}:null;}
  return {identify,index,lookup,speciesId,formId,formInfo,regionalBias,types};
 }
 const exported={normalize,resolver};if(typeof module!=='undefined'&&module.exports){module.exports=exported;return;}root.PokemonImageResolver=exported;
 const resolve=resolver(root.PokedexData?.species||[]),fallback='assets/pokemon-placeholder.svg';let catalog=resolve.index([]),report=null,token='',pending=null;const broken=new Map();
 async function api(path,body){if(!token){const session=await(await fetch('/api/session',{cache:'no-store'})).json();token=session.token;}const r=await fetch(path,{method:body?'POST':'GET',headers:{'X-Toolkit-Token':token,...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined,cache:'no-store'});if(!r.ok)throw Error('Catálogo indisponível. Tente atualizar novamente.');return r.json();}
 function display(){const $=id=>document.getElementById(id);if(!$('images-status'))return;$('images-status').textContent=report?'Catálogo local atualizado. Imagens incompletas não bloqueiam o Toolkit.':'Abra CobbleverseToolkit.exe para usar o catálogo de pastas locais.';$('images-directory').textContent=report?'Pasta: '+report.directory:'';$('images-counts').textContent=report?`${report.found} arquivos encontrados · ${catalog.normal} imagens normais · ${catalog.shiny} shiny reconhecidas`:'';const list=$('images-issues');list.replaceChildren();const issues=[...(report?.issues||[]),...catalog.issues,...broken.values()];for(const issue of issues){const li=document.createElement('li');li.textContent=(issue.file?issue.file+' — ':'')+issue.reason;list.append(li);}if(!issues.length&&report){const li=document.createElement('li');li.textContent='Nenhum problema identificado no catálogo.';list.append(li);}}
 function updateImage(img){const query=JSON.parse(img.dataset.pokemonImage),e=resolve.lookup(catalog,query.species,query.form,query.shiny);const src=e&&!broken.has(e.id)?'/images/'+e.id+'?token='+encodeURIComponent(token):fallback;img.onerror=()=>{if(src===fallback)return;broken.set(e.id,{file:e.file,reason:'O navegador não conseguiu decodificar esta imagem.'});img.onerror=null;img.src=fallback;img.alt='Imagem local indisponível';display();};if(img.getAttribute('src')!==src)img.src=src;img.title=e?.approximate?'Representação aproximada: imagem base da mesma espécie para viés evolutivo regional.':'';img.alt=src===fallback?'Imagem correspondente indisponível offline':(query.shiny?'Shiny · ':'')+query.species+(query.form?' · '+query.form:'')+(e?.approximate?' · representação aproximada (imagem base)':'');}
 function create(species,form='',shiny=false){const img=document.createElement('img');img.className='pokemon-image';img.loading='lazy';img.decoding='async';img.dataset.pokemonImage=JSON.stringify({species,form,shiny});updateImage(img);return img;}
 async function refresh(rescan=false){if(location.protocol==='file:'){display();return;}if(pending)return pending;pending=(async()=>{try{report=await api(rescan?'/api/images/refresh':'/api/images',rescan?{}:null);catalog=resolve.index(report.entries);broken.clear();document.querySelectorAll('img[data-pokemon-image]').forEach(updateImage);display();}catch(e){const status=document.getElementById('images-status');if(status)status.textContent=e.message;}finally{pending=null;}})();return pending;}
 root.PokemonImages={create,refresh,types:resolve.types,formInfo:resolve.formInfo,resolve:(id,form,shiny)=>resolve.lookup(catalog,id,form,shiny)};
 document.getElementById('images-refresh')?.addEventListener('click',()=>refresh(true));
 window.addEventListener('pageshow',()=>refresh());refresh();
})(globalThis);
