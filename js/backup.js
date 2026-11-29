(function(r){'use strict';const schema='cobbleverse.toolkit.backup/1',limit=10*1024*1024,clone=x=>JSON.parse(JSON.stringify(x));
 function parse(text){if(typeof text!=='string'||text.length>limit)throw Error('Backup excede 10 MiB.');const d=JSON.parse(text,(k,v)=>{if(['__proto__','constructor','prototype'].includes(k))throw Error('Chave não permitida.');return v;});if(d.schema!==schema||!d.data||typeof d.data!=='object')throw Error('Backup do Toolkit incompatível.');const x=d.data;for(const k of ['history','favorites','points','projects'])if(!Array.isArray(x[k])||x[k].length>10000)throw Error('Lista inválida: '+k);
 for(const entry of [...x.history,...x.favorites])if(!entry||typeof entry.command!=='string'||entry.command.length>3000||!/^\/(pokeedit|tp|execute|locate|gamemode|gamerule|difficulty|time|weather|spawnpoint|setworldspawn|forceload|checkspawn)( |$)/.test(entry.command)||!entry.input||typeof entry.input!=='object'||Array.isArray(entry.input)||typeof entry.date!=='string'||!Number.isFinite(Date.parse(entry.date)))throw Error('Comando salvo inválido.');
 for(const e of x.favorites)if(typeof e.name!=='string'||!e.name.trim()||e.name.length>60)throw Error('Favorito inválido.');
 for(const p of x.points){r.CobbleExploration.point(p);if(typeof p.id!=='string'||p.id.length>200)throw Error('ID de ponto inválido.');}
 for(const p of x.projects){r.CobbleProjects.validate(p);if(typeof p.id!=='string'||p.id.length>200)throw Error('ID de projeto inválido.');}
 if(!x.collection||typeof x.collection!=='object'||Array.isArray(x.collection))throw Error('Coleção inválida.');for(const [id,v]of Object.entries(x.collection)){if(!r.CobblePokedex.byId.has(id))throw Error('Espécie desconhecida: '+id);r.CobblePokedex.collectionEntry(v);}
 if(x.economy){if(!r.CobbleEconomy)throw Error('Abra este backup na V1.5.');r.CobbleEconomy.validate(x.economy);}
 if(typeof x.manifestText!=='string')throw Error('Manifesto inválido.');if(x.manifestText)r.CobbleManifest.parse(x.manifestText,r.PokedexData.meta.mods);return x;
 }
 function merge(current,incoming){const out=clone(current),key=x=>JSON.stringify(x),union=(a,b)=>{const keys=new Set(a.map(key));return [...a,...b.filter(x=>{const s=key(x);if(keys.has(s))return false;keys.add(s);return true;})].map(clone);};out.favorites=union(out.favorites,incoming.favorites);if(out.favorites.length>100)throw Error('A união supera 100 favoritos; organize os favoritos antes de importar.');out.history=union(out.history,incoming.history).sort((a,b)=>Date.parse(b.date)-Date.parse(a.date)).slice(0,50);
 for(const list of ['points','projects']){const strip=x=>{const v=clone(x);delete v.id;return key(v);};for(const entry of incoming[list]){if(out[list].some(x=>strip(x)===strip(entry)))continue;const item=clone(entry);while(out[list].some(x=>x.id===item.id))item.id+='-import';out[list].push(item);}}
 for(const [id,v]of Object.entries(incoming.collection)){const old=out.collection[id];out.collection[id]=old?{capture:['none','caught','shiny'][Math.max(['none','caught','shiny'].indexOf(old.capture),['none','caught','shiny'].indexOf(v.capture))],wanted:old.wanted||v.wanted,production:old.production||v.production}:clone(v);}
 if(incoming.economy)out.economy=r.CobbleEconomy.merge(out.economy,incoming.economy);
 if(!out.manifestText)out.manifestText=incoming.manifestText;return out;
 }
 r.CobbleBackup={schema,limit,parse,merge,export:data=>JSON.stringify({schema,exported_at:new Date().toISOString(),data},null,2)};if(typeof module!=='undefined'&&module.exports)module.exports=r.CobbleBackup;
})(globalThis);
