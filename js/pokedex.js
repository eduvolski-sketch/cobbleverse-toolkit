(function(root){
 'use strict';
 const D=root.PokedexData||(typeof require==='function'?require('./pokedex-data.js'):null);
 const T=root.TypeData||(typeof require==='function'?require('./type-data.js'):null);
 const stats=['hp','attack','defence','special_attack','special_defence','speed'];
 const names={normal:'Normal',fire:'Fogo',water:'Água',electric:'Elétrico',grass:'Planta',ice:'Gelo',fighting:'Lutador',poison:'Veneno',ground:'Terra',flying:'Voador',psychic:'Psíquico',bug:'Inseto',rock:'Pedra',ghost:'Fantasma',dragon:'Dragão',dark:'Sombrio',steel:'Aço',fairy:'Fada'};
 const norm=s=>String(s??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
 const byId=new Map(D.species.map(x=>[x.id,x]));
 function declared(r){return r.implemented===true||[...r.variants,...r.patches].some(x=>x.data.implemented===true);}
 function implementation(r){return r.implemented===true?'Implementado no JAR base; confira alterações locais':declared(r)?'Implementação declarada em mod/datapack local; disponibilidade não testada':'Espécie catalogada; implementação não confirmada nos arquivos';}
 function rules(row,scope){return scope==='upstream'?row.upstreamSpawns:row.spawns;}
 function filter(input={}){
   const q=norm(input.q),numeric=/^#?\d+$/.test(q)?Number(q.replace('#','')):null;
   const rows=D.species.filter(r=>{
     const sp=rules(r,input.scope);
     return (!q||(numeric!==null?r.number===numeric:norm(r.name+' '+r.id).includes(q)))&&(!input.generation||r.generation===Number(input.generation))&&(!input.type||r.types.includes(input.type))&&(!input.biome||sp.some(s=>s.biomeRefs.includes(input.biome)||s.biomes.includes(input.biome)))&&(!input.rarity||(input.rarity==='unknown'?!sp.length:sp.some(s=>s.rule.bucket===input.rarity)))&&(!input.resource||(input.resource==='unknown'?!r.pasture.resources.length:r.pasture.resources.includes(input.resource)))&&(!input.implementation||(input.implementation==='yes'?declared(r):!declared(r)));
   });
   const key=input.sort||'number',dir=input.direction==='asc'?1:-1;
   return rows.sort((a,b)=>key==='name'?a.name.localeCompare(b.name,'pt-BR'):key==='number'?a.number-b.number:(value(a,key)-value(b,key))*dir||a.number-b.number);
 }
 function value(r,key){return key==='total'?stats.reduce((n,k)=>n+(r.stats?.[k]||0),0):r.stats?.[key]||0;}
 function page(rows,n=1,size=24){const count=Math.max(1,Math.ceil(rows.length/size));n=Math.min(count,Math.max(1,Math.floor(Number(n)||1)));return {rows:rows.slice((n-1)*size,n*size),page:n,pages:count,total:rows.length};}
 function effectiveness(types){if(!Array.isArray(types)||!types.length||types.length>2||types.some(t=>!T.chart[t]))throw Error('Tipos inválidos.');return Object.keys(names).map(attack=>({type:attack,multiplier:[...new Set(types)].reduce((m,def)=>m*({0:1,1:2,2:0.5,3:0}[T.chart[def][attack]??0]),1)}));}
 function collectionEntry(i){if(!i||!['none','caught','shiny'].includes(i.capture)||typeof i.wanted!=='boolean'||typeof i.production!=='boolean')throw Error('Estado da coleção inválido.');return {capture:i.capture,wanted:i.wanted,production:i.production};}
 function progress(collection){const groups=Array.from({length:10},(_,generation)=>({generation,total:0,caught:0,shiny:0}));for(const r of D.species){const captured=['caught','shiny'].includes(collection[r.id]?.capture);for(const i of [0,r.generation]){groups[i].total++;groups[i].caught+=Number(captured);groups[i].shiny+=Number(collection[r.id]?.capture==='shiny');}}return groups;}
 function checkspawn(rarity){if(!['common','uncommon','rare','ultra-rare'].includes(rarity))return {command:'',errors:['Bucket não confirmado para este atalho. Use /checkspawn e TAB no jogo.']};return {command:'/checkspawn '+rarity,errors:[]};}
 function toEditor(id,form){if(!byId.has(id))throw Error('Espécie desconhecida.');form.elements.namedItem('species').value=id;form.dispatchEvent(new Event('input',{bubbles:true}));}
 function evolutionText(e){const variants={level_up:'Evolução por nível',item_interact:'Interagir com item',trade:'Troca'};const parts=[variants[e.variant]||'Método: '+e.variant];if(e.requiredContext)parts.push('Contexto/item: '+e.requiredContext);if(e.consumeHeldItem)parts.push('Consome item segurado');for(const r of e.requirements||[]){if(r.variant==='level')parts.push('Nível mínimo '+r.minLevel);else if(r.variant==='friendship')parts.push('Amizade mínima '+r.amount);else parts.push('Requisito '+r.variant+': '+JSON.stringify(r));}return parts.join(' · ');}
 root.CobblePokedex={data:D,stats,names,filter,page,effectiveness,collectionEntry,progress,checkspawn,toEditor,evolutionText,rules,byId,implementation,declared};if(typeof module!=='undefined'&&module.exports)module.exports=root.CobblePokedex;
})(globalThis);
