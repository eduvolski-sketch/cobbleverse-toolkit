(function(root) {
  'use strict';
  const KEY = 'cobbleverse-toolkit:v1';
  function createStore(getStorage) {
    let persistent = true, data = {history:[],favorites:[],points:[],projects:[],collection:{},manifestText:''};
    const valid = x => x && typeof x.command === 'string' && /^\/(pokeedit|tp|execute|locate|gamemode|gamerule|difficulty|time|weather|spawnpoint|setworldspawn|forceload|checkspawn)( |$)/.test(x.command) && x.command.length < 3000 && x.input && typeof x.input === 'object' && !Array.isArray(x.input);
    try {
      const storage = getStorage();
      storage.setItem(KEY+':probe','1'); storage.removeItem(KEY+':probe');
      const saved = JSON.parse(storage.getItem(KEY) || 'null');
      if(saved) {
        data.history = Array.isArray(saved.history) ? saved.history.filter(valid).slice(0,50) : [];
        data.favorites = Array.isArray(saved.favorites) ? saved.favorites.filter(x => valid(x) && typeof x.name === 'string').slice(0,100) : [];
        data.points = Array.isArray(saved.points) ? saved.points.filter(p=>p&&typeof p.id==='string'&&typeof p.name==='string') : [];
        data.projects = Array.isArray(saved.projects) ? saved.projects.filter(p=>p&&typeof p.id==='string'&&typeof p.name==='string') : [];
        if(saved.collection && typeof saved.collection==='object' && !Array.isArray(saved.collection))for(const [id,v] of Object.entries(saved.collection))if(/^[a-z][a-z0-9_-]{0,99}$/.test(id)&&!['__proto__','constructor','prototype'].includes(id)&&v&&['none','caught','shiny'].includes(v.capture))data.collection[id]={capture:v.capture,wanted:v.wanted===true,production:v.production===true};
        
        if(typeof saved.manifestText==='string'&&saved.manifestText.length<=2097152)data.manifestText=saved.manifestText;
        if(saved.economy) data.economy=root.CobbleEconomy?root.CobbleEconomy.validate(saved.economy):saved.economy;
      }
    } catch { persistent = false; }
    function save() { try { getStorage().setItem(KEY,JSON.stringify(data)); } catch { persistent = false; } }
    function entry(command,input) { return {command,input:JSON.parse(JSON.stringify(input)),date:new Date().toISOString()}; }
    return {
      get persistent() { return persistent; },
      setEconomy(value){const next=root.CobbleEconomy.validate(value);data.economy=next;save();},
      setCollection(id,input) { if(!root.CobblePokedex.byId.has(id))throw Error('Espécie desconhecida.');data.collection[id]=root.CobblePokedex.collectionEntry(input);save(); },
      setManifest(text) { if(text)root.CobbleManifest.parse(text,root.PokedexData.meta.mods);data.manifestText=text;save(); },
      snapshot:() => JSON.parse(JSON.stringify(data)),
      importBackup(incoming) {
        const checked=root.CobbleBackup.parse(root.CobbleBackup.export(incoming)),merged=root.CobbleBackup.merge(data,checked),storage=getStorage();
        storage.setItem(KEY+':migration:'+Date.now(),JSON.stringify({before:data,incoming:checked}));
        storage.setItem(KEY,JSON.stringify(merged));data=merged;persistent=true;
      },
      record(command,input) { data.history.unshift(entry(command,input)); data.history = data.history.slice(0,50); save(); },
      favorite(name,command,input) {
        name = name.trim();
        if(!name || name.length > 60) throw Error('Dê ao favorito um nome de 1 a 60 caracteres.');
        if(data.favorites.length >= 100) throw Error('Limite de 100 favoritos atingido.');
        data.favorites.unshift({...entry(command,input),name}); save();
      },
      removeFavorite(index) { data.favorites.splice(index,1); save(); }
      ,upsertPoint(input,id) {
        const p=root.CobbleExploration.point(input);
        if(id&&!data.points.some(x=>x.id===id))throw Error('Ponto não encontrado.');
        p.id=id||('p-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2));
        if(id)data.points=data.points.map(x=>x.id===id?p:x);else data.points.push(p);
        save();return p.id;
      },removePoint(id){data.points=data.points.filter(p=>p.id!==id);save();}
      ,upsertProject(input,id){const p=root.CobbleProjects.validate(input);if(id&&!data.projects.some(x=>x.id===id))throw Error('Projeto não encontrado.');p.id=id||('project-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2));if(id)data.projects=data.projects.map(x=>x.id===id?p:x);else data.projects.push(p);save();return p.id;},removeProject(id){data.projects=data.projects.filter(p=>p.id!==id);save();}
    };
  }
  root.CobbleStorage = {createStore};
  if(typeof module !== 'undefined' && module.exports) module.exports = {createStore};
})(globalThis);
