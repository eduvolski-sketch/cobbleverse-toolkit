(function(root){
  'use strict';
  const categories=['casa','cidade','Waystone','ginásio','fazenda','bioma','outros'];
  const identifier=v=>typeof v==='string' && /^[a-z0-9_.-]+:[a-z0-9_./-]+$/.test(v) && v.length<=180;
  function coordinate(value,relative=true){
    const v=String(value??'').trim();
    if(!/^(?:~(?:-?(?:\d+(?:\.\d*)?|\.\d+))?|-?(?:\d+(?:\.\d*)?|\.\d+))$/.test(v))throw Error('Use coordenadas numéricas ou relativas como ~, ~10 e ~-5.');
    if(!relative && v.startsWith('~'))throw Error('Pontos de interesse precisam de coordenadas absolutas.');
    const n=Number(v.replace('~','')||0);
    if(!Number.isFinite(n)||Math.abs(n)>29999999)throw Error('Coordenada fora do limite conservador de ±29.999.999.');
    return v;
  }
  function teleport(input){
    try{
      const coords=['x','y','z'].map(k=>coordinate(input.current?'~':input[k]));
      if(!coords[1].startsWith('~')&&Math.abs(Number(coords[1]))>19999999)throw Error('Y fora do limite conservador de ±19.999.999.');
      const dimension=String(input.dimension||'').trim();
      if(dimension&&!identifier(dimension))throw Error('Dimensão: use namespace:identificador.');
      if(dimension&&coords.some(v=>v.startsWith('~')))throw Error('Ao escolher uma dimensão, informe coordenadas absolutas para evitar escala relativa entre dimensões.');
      const command=(dimension?`/execute in ${dimension} run tp @s `:'/tp @s ')+coords.join(' ');
      return {command,errors:[],steps:['/gamemode spectator @s',command,'/gamemode survival @s']};
    }catch(e){return {command:'',steps:[],errors:[e.message]};}
  }
  function locate(kind,id){
    id=String(id||'').trim();
    if(!['biome','structure'].includes(kind)||!identifier(id))return {command:'',errors:['Selecione ou informe um ID completo (namespace:identificador), confirmado com TAB no jogo.']};
    return {command:`/locate ${kind} ${id}`,errors:[]};
  }
  function point(input){
    const p={name:String(input.name||'').trim(),dimension:String(input.dimension||'').trim(),category:input.category};
    if(!p.name||p.name.length>80)throw Error('Nome: use de 1 a 80 caracteres.');
    if(!identifier(p.dimension))throw Error('Informe a dimensão como namespace:identificador.');
    if(!categories.includes(p.category))throw Error('Categoria inválida.');
    for(const k of ['x','y','z'])p[k]=coordinate(input[k],false);
    if(Math.abs(Number(p.y))>19999999)throw Error('Y fora do limite conservador de ±19.999.999.');
    return p;
  }
  const normalize=v=>String(v).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const search=(list,q)=>list.filter(row=>normalize(Object.values(row).join(' ')).includes(normalize(q).trim()));
  const api={categories,identifier,coordinate,teleport,locate,point,search};root.CobbleExploration=api;
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(globalThis);
