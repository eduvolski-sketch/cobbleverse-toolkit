(function(){
 'use strict';
 const $=id=>document.getElementById(id), E=CobbleExploration,T=Toolkit,store=T.store;
 let selection=null,manual=null,editing=null;
 const data=form=>Object.fromEntries(new FormData(form).entries());
 const button=(label,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=label;b.onclick=fn;return b;};
 function navigate(section){
   const key=['exploration','shortcuts','world','automation','projects','pokedex','economy','settings'].includes(section)?section:'editor';
   $('pokemon-panel').hidden=key!=='editor';$('exploration-panel').hidden=key!=='exploration';$('shortcuts-panel').hidden=key!=='shortcuts';
   for(const id of ['world','automation','projects','pokedex','economy','settings'])if($(id+'-panel'))$(id+'-panel').hidden=key!==id;
   document.querySelectorAll('nav a').forEach(a=>{const active=a.hash==='#'+key;a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
   document.getElementById('favorites').closest('.library').hidden=!['editor','exploration','world','pokedex'].includes(key);
   if(location.hash!=='#'+key)location.hash=key;
 }
 T.navigate=navigate;window.addEventListener('hashchange',()=>navigate(location.hash.slice(1)));navigate(location.hash.slice(1));
 function show(result,input){selection=result.command?{command:result.command,input:{...input,_section:'exploration'}}:null;manual=null;$('explore-manual').hidden=true;$('explore-command').value=result.command;$('explore-copy').disabled=$('explore-save').disabled=!selection;$('explore-status').textContent=result.errors.join(' ');}
 function steps(input){const result=E.teleport(input);$('safe-steps').replaceChildren();if(result.errors.length)return result;
   ['1. Entrar em espectador','2. Teletransportar','3. Voltar à sobrevivência após conferir o piso'].forEach((label,i)=>{$('safe-steps').appendChild(button(label,()=>show({command:result.steps[i],errors:[]},{kind:'tp',...input,step:i})));});return result;}
 $('tp-form').onsubmit=e=>{e.preventDefault();const input=data(e.target);input.current=e.target.elements.current.checked;show(steps(input),{kind:'tp',...input,step:1});};
 $('tp-form').oninput=()=>{$('safe-steps').replaceChildren();show({command:'',errors:['Gere novamente após alterar o destino.']},{});};
 $('tp-form').elements.current.onchange=e=>{for(const k of ['x','y','z'])$('tp-form').elements[k].disabled=e.target.checked;};
 const structures=ExplorationCatalog.structures;
 structures.forEach(([label,id])=>$('structure-select').add(new Option(label,id)));
 [['large','Vilas grandes do Cobbleverse — confirmar com TAB'],['center','Centros Pokémon — confirmar com TAB'],['gym','Ginásios — confirmar com TAB'],['custom','Outra estrutura / mod — ID manual']].forEach(([id,label])=>$('structure-select').add(new Option(label,id)));
 function structureChange(){const id=$('structure-select').value,known=E.identifier(id);$('structure-id').value=known?id:'';$('structure-help').textContent=known?'ID confirmado nas fontes indicadas no README. Busca na dimensão atual.':'ID não confirmado para Cobbleverse 1.8.0. No chat: /locate structure + espaço + TAB. Procure a estrutura disponível e copie o ID completo abaixo. Não há comando copiável enquanto o ID estiver vazio.';}
 $('structure-select').onchange=structureChange;structureChange();
 $('locate-structure').onclick=()=>show(E.locate('structure',$('structure-id').value),{kind:'structure',id:$('structure-id').value});
 const biomeNames={'minecraft:plains':'Planícies','minecraft:desert':'Deserto','minecraft:forest':'Floresta','minecraft:taiga':'Taiga','minecraft:cherry_grove':'Cerejeiras','minecraft:swamp':'Pântano','minecraft:deep_dark':'Escuridão profunda','minecraft:jungle':'Selva','minecraft:the_end':'O End','minecraft:nether_wastes':'Ermos do Nether','minecraft:mushroom_fields':'Campos de cogumelos'};
 function biomes(){const previous=$('biome-select').value;$('biome-select').replaceChildren(new Option('Selecione um bioma',''));E.search(ExplorationCatalog.biomes.map(id=>({id,name:biomeNames[id]||id})), $('biome-search').value).forEach(x=>$('biome-select').add(new Option(x.name===x.id?x.id:x.name+' · '+x.id,x.id)));$('biome-select').value=previous;}
 $('biome-search').oninput=biomes;biomes();$('biome-select').onchange=()=>{$('biome-id').value=$('biome-select').value;};
 $('locate-biome').onclick=()=>show(E.locate('biome',$('biome-id').value),{kind:'biome',id:$('biome-id').value});
 function persistNotice(){T.refresh();$('poi-status').textContent=store.persistent?'Ponto salvo.':'Ponto salvo apenas nesta sessão: armazenamento indisponível.';}
 $('explore-copy').onclick=async()=>{if(!selection)return;const chosen=JSON.parse(JSON.stringify(selection));const mode=await CobbleClipboard.copy(chosen.command,navigator,document);if(mode==='manual'){manual=chosen;$('explore-command').focus();$('explore-command').select();$('explore-manual').hidden=false;$('explore-status').textContent='Pressione Ctrl+C e confirme a cópia.';}else{store.record(chosen.command,chosen.input);T.refresh();$('explore-status').textContent=store.persistent?'Copiado e registrado no histórico.':'Copiado; histórico somente nesta sessão.';}};
 $('explore-manual').onclick=()=>{if(!manual)return;store.record(manual.command,manual.input);manual=null;$('explore-manual').hidden=true;T.refresh();$('explore-status').textContent='Cópia manual registrada.';};
 $('explore-save').onclick=()=>{if(!selection)return;try{store.favorite($('explore-name').value,selection.command,selection.input);T.refresh();$('explore-status').textContent=store.persistent?'Favorito salvo.':'Favorito salvo apenas nesta sessão.';}catch(e){$('explore-status').textContent=e.message;}};
 T.loadExploration=input=>{navigate('exploration');if(input.kind==='tp'){for(const k of ['x','y','z','dimension'])$('tp-form').elements[k].value=input[k]||'';$('tp-form').elements.current.checked=!!input.current;for(const k of ['x','y','z'])$('tp-form').elements[k].disabled=!!input.current;const r=steps(input);if(r.command&&[0,1,2].includes(input.step))r.command=r.steps[input.step];show(r,input);}else{const kind=input.kind;$(kind==='biome'?'biome-id':'structure-id').value=input.id||'';show(E.locate(kind,input.id),input);}$('explore-command').scrollIntoView({block:'center'});};
 E.categories.forEach(c=>$('poi-category').add(new Option(c,c)));
 function points(){const list=$('poi-list');list.replaceChildren();const rows=E.search(store.snapshot().points,$('poi-search').value);if(!rows.length){const p=document.createElement('p');p.textContent='Nenhum ponto encontrado.';list.appendChild(p);}
 rows.forEach(p=>{const a=document.createElement('article');a.className='saved-item';const title=document.createElement('strong');title.textContent=p.name;const detail=document.createElement('p');detail.textContent=`${p.x}, ${p.y}, ${p.z} · ${p.dimension} · ${p.category}`;a.append(title,detail,button('Teletransportar',()=>T.loadExploration({...p,kind:'tp',step:1})),button('Editar',()=>{editing=p.id;for(const k of ['name','x','y','z','dimension','category'])$('poi-form').elements[k].value=p[k];$('poi-status').textContent='Editando: '+p.name;$('poi-form').elements.name.focus();}),button('Excluir',()=>{store.removePoint(p.id);if(editing===p.id)resetPoint();points();T.refresh();}));list.appendChild(a);});}
 function resetPoint(){editing=null;$('poi-form').reset();$('poi-status').textContent='Novo ponto.';}
 $('poi-form').onsubmit=e=>{e.preventDefault();try{store.upsertPoint(data(e.target),editing);resetPoint();points();persistNotice();}catch(error){$('poi-status').textContent=error.message;}};
 $('poi-cancel').onclick=resetPoint;$('poi-search').oninput=points;points();
 const cats=[...new Set(CobbleShortcuts.entries.map(x=>x.category))];cats.forEach(c=>$('shortcut-category').add(new Option(c,c)));
 function shortcuts(){const rows=CobbleShortcuts.search($('shortcut-search').value,$('shortcut-category').value);$('shortcut-count').textContent=rows.length+' atalhos encontrados';$('shortcut-list').replaceChildren();rows.forEach(x=>{const card=document.createElement('article');card.className='card';const title=document.createElement('h2');title.textContent=x.key+' · '+x.description;card.appendChild(title);for(const text of [x.category+' · '+x.origin,x.status,x.instructions,'Atenção: '+x.warning]){const p=document.createElement('p');p.textContent=text;card.appendChild(p);}const a=document.createElement('a');a.textContent='Fonte (requer internet)';a.href=x.source;card.appendChild(a);$('shortcut-list').appendChild(card);});}
 $('shortcut-search').oninput=shortcuts;$('shortcut-category').onchange=shortcuts;shortcuts();
})();
