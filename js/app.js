/* Scripts clássicos: execução direta via file://, sem imports ou fetch. */
(function() {
  'use strict';
  const C = CobbleCommands, $ = id => document.getElementById(id);
  const form = $('pokemon-form'), store = CobbleStorage.createStore(() => window.localStorage);
  window.Toolkit={store,refresh:()=>renderLists()};
  let current, pendingManual = null;
  const names = {hardy:'Resistente',lonely:'Solitária',brave:'Valente',adamant:'Firme',naughty:'Travessa',bold:'Ousada',docile:'Dócil',relaxed:'Relaxada',impish:'Sagaz',lax:'Descontraída',timid:'Tímida',hasty:'Apressada',serious:'Séria',jolly:'Alegre',naive:'Ingênua',modest:'Modesta',mild:'Afável',quiet:'Quieta',bashful:'Acanhada',rash:'Precipitada',calm:'Calma',gentle:'Gentil',sassy:'Atrevida',careful:'Cuidadosa',quirky:'Peculiar'};
  for(const n of C.natures) $('nature').add(new Option(`${names[n]} · ${n}`,n));
  for(const b of C.balls) $('pokeball').add(new Option(b.replace(/_/g,' ').replace(/\b\w/g,x=>x.toUpperCase()),b));
  for(const [stat,label] of C.stats) {
    const row = document.createElement('div'); row.className = 'stat-row';
    const name = document.createElement('span'); name.textContent = label; row.appendChild(name);
    for(const kind of ['iv','ev']) {
      const input = document.createElement('input'); input.name = stat+'_'+kind; input.type = 'number'; input.min = 0; input.max = kind === 'iv' ? 31 : 252; input.step = 1; input.placeholder = '—'; input.setAttribute('aria-label',`${label} ${kind.toUpperCase()}`); row.appendChild(input);
    }
    $('stats').appendChild(row);
  }
  function read() { return Object.fromEntries(new FormData(form).entries()); }
  function persistence() { $('storage-status').hidden = store.persistent; $('storage-status').textContent = 'Armazenamento local indisponível: favoritos e histórico serão mantidos apenas nesta sessão.'; }
  function update() {
    current = C.generate(read());
    // Number inputs can expose an empty value while holding invalid typed text.
    for(const el of form.elements) if(el.validity && el.validity.badInput) current.errors.push({field:el.name,message:'Informe um número inteiro válido.'});
    if(current.errors.length) current.command = '';
    $('command').value = current.command;
    $('copy').disabled = $('save-favorite').disabled = !current.command;
    $('errors').replaceChildren();
    for(const el of form.elements) if(el.name) { el.removeAttribute('aria-invalid'); el.removeAttribute('aria-describedby'); }
    current.errors.forEach(e => { const li = document.createElement('li'); li.textContent = e.message; $('errors').appendChild(li); const el = form.elements.namedItem(e.field); if(el) { el.setAttribute('aria-invalid','true'); el.setAttribute('aria-describedby','errors'); } });
    $('iv-percent').textContent = current.ivPercent === null ? '—' : current.ivPercent.toFixed(1)+'%';
    $('iv-progress').value = current.ivPercent || 0;
    $('iv-count').textContent = `${current.ivCount}/6 IVs informados · vazios não entram no percentual`;
    $('ev-used').textContent = `${current.evTotal} / 510`;
    $('ev-progress').value = current.evTotal;
    $('ev-remaining').textContent = current.evTotal > 510 ? `${current.evTotal-510} acima do limite` : `${510-current.evTotal} restantes no orçamento informado`;
    $('ev-remaining').classList.toggle('invalid',current.evTotal > 510);
    pendingManual = null; $('manual').hidden = true; $('feedback').textContent = '';
  }
  function renderLists() {
    persistence(); const data = store.snapshot();
    for(const type of ['favorites','history']) {
      const container = $(type); container.replaceChildren();
      if(!data[type].length) { const empty = document.createElement('p'); empty.className='empty'; empty.textContent=type==='favorites'?'Nenhum favorito salvo. Dê um nome à sua primeira configuração.':'Seu próximo comando copiado aparecerá aqui.'; container.appendChild(empty); }
      data[type].forEach((entry,index) => {
        const item=document.createElement('article'); item.className='saved-item';
        const title=document.createElement('strong'); title.textContent=entry.name || new Date(entry.date).toLocaleString('pt-BR'); item.appendChild(title);
        const code=document.createElement('code'); code.textContent=entry.command; item.appendChild(code);
        const load=document.createElement('button'); load.textContent=entry.input._section==='pokedex'?'Carregar na Pokédex':entry.input._section==='world'?'Carregar em Mundo':entry.input._section==='exploration'?'Carregar em Exploração':'Carregar no editor'; load.addEventListener('click',() => {
          if(entry.input._section==='pokedex'){window.Toolkit.loadPokedex(entry.input);return;}
          if(entry.input._section==='world'){window.Toolkit.loadWorld(entry.input);return;}
          if(entry.input._section==='exploration'){window.Toolkit.loadExploration(entry.input);return;}
          window.Toolkit.navigate?.('editor');
          form.reset(); for(const [key,value] of Object.entries(entry.input)) { const el=form.elements.namedItem(key); if(el && typeof value!=='object') el.value=String(value); }
          update(); $('editor').scrollIntoView({behavior:'smooth'}); form.elements.slot.focus();
        }); item.appendChild(load);
        if(type==='favorites') { const remove=document.createElement('button'); remove.textContent='Excluir'; remove.addEventListener('click',()=>{store.removeFavorite(index);renderLists();}); item.appendChild(remove); }
        container.appendChild(item);
      });
    }
  }
  form.addEventListener('submit',e=>e.preventDefault());
  form.addEventListener('input',update); form.addEventListener('change',update);
  form.addEventListener('reset',()=>setTimeout(update,0));
  for(const [id,value] of [['max-ivs',31],['zero-ivs',0]]) $(id).addEventListener('click',()=>{for(const [s] of C.stats) form.elements[s+'_iv'].value=value;update();});
  $('copy').addEventListener('click',async()=>{
    update(); if(!current.command) return;
    const command=current.command,input=read(); $('copy').disabled=true;
    const mode=await CobbleClipboard.copy(command,navigator,document);
    $('copy').disabled=!current.command;
    if(mode==='manual') { pendingManual={command,input}; $('command').value=command; $('command').focus(); $('command').select(); $('manual').hidden=false; $('feedback').textContent='O navegador bloqueou a cópia automática. Use Ctrl+C.'; }
    else { store.record(command,input);renderLists();$('feedback').textContent='Comando copiado e adicionado ao histórico.'; }
  });
  $('confirm-copy').addEventListener('click',()=>{if(!pendingManual)return;store.record(pendingManual.command,pendingManual.input);pendingManual=null;$('manual').hidden=true;renderLists();$('feedback').textContent='Cópia manual confirmada e salva no histórico.';});
  $('save-favorite').addEventListener('click',()=>{
    update();if(!current.command)return;
    try {store.favorite($('favorite-name').value,current.command,read());$('favorite-name').value='';renderLists();$('feedback').textContent='Favorito salvo.';} catch(e) {$('feedback').textContent=e.message;$('favorite-name').focus();}
  });
  renderLists();update();
})();
