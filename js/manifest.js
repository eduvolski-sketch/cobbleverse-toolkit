(function(root){
 'use strict';
 const MAX=2*1024*1024;
 function parse(text,known=[]){
   if(typeof text!=='string'||text.length>MAX)throw Error('Manifesto excede 2 MiB de texto.');
   let d;try{d=JSON.parse(text);}catch{throw Error('JSON inválido. Selecione modrinth.index.json extraído do .mrpack.');}
   const plain=x=>x&&typeof x==='object'&&!Array.isArray(x);
   if(!plain(d)||d.formatVersion!==1||d.game!=='minecraft'||typeof d.name!=='string'||!d.name.trim()||d.name.length>200||typeof d.versionId!=='string'||d.versionId.length>200||!Array.isArray(d.files)||d.files.length>5000||!plain(d.dependencies))throw Error('Manifesto Modrinth v1 inválido.');
   if(Object.entries(d.dependencies).some(([k,v])=>k.length>80||typeof v!=='string'||v.length>100))throw Error('Dependências inválidas.');
   const paths=new Set(),files=[];
   for(const f of d.files){
     if(!plain(f)||typeof f.path!=='string'||f.path.length>500||!/^[^\\:\u0000-\u001f]+$/.test(f.path)||f.path.startsWith('/')||f.path.split('/').some(p=>p==='..'||p==='.'||!p)||paths.has(f.path))throw Error('Caminho inválido ou duplicado no manifesto.');
     paths.add(f.path);
     if(!Array.isArray(f.downloads)||!f.downloads.length||f.downloads.some(u=>{try{return typeof u!=='string'||u.length>2000||new URL(u).protocol!=='https:';}catch{return true;}})||!plain(f.hashes)||!/^[a-f0-9]{40}$/i.test(f.hashes.sha1||'')||!/^[a-f0-9]{128}$/i.test(f.hashes.sha512||'')||!Number.isSafeInteger(f.fileSize)||f.fileSize<0)throw Error('Arquivo sem URLs HTTPS, hashes ou tamanho válidos.');
     if(f.env&&(!plain(f.env)||Object.entries(f.env).some(([k,v])=>!['client','server'].includes(k)||!['required','optional','unsupported'].includes(v))))throw Error('Ambiente inválido.');
     if(!f.path.startsWith('mods/')||!f.path.toLowerCase().endsWith('.jar'))continue;
     const file=f.path.slice(5),match=known.find(m=>m.file===file);
     files.push({path:f.path,file,id:match?.id||null,name:match?.name||file,version:match?.version||'não identificada offline',identified:!!match,env:{client:f.env?.client||'required',server:f.env?.server||'required'}});
   }
   return {name:d.name,versionId:d.versionId,dependencies:d.dependencies,files,totalFiles:d.files.length};
 }
 function status(manifest,id,known=[]){if(!manifest)return known.some(m=>m.id===id)?'Encontrado no snapshot local auditado; não verifica esta sessão do jogo.':'Sem evidência no snapshot.';const found=manifest.files.filter(f=>f.id===id);if(!found.length)return 'Não identificado no manifesto; nomes desconhecidos e overrides podem impedir identificação.';return 'Declarado no manifesto por nome de arquivo reconhecido; não comprova instalação nem execução. '+found.map(f=>'Cliente: '+f.env.client+'; servidor: '+f.env.server).join(' ');}
 root.CobbleManifest={parse,status,MAX};if(typeof module!=='undefined'&&module.exports)module.exports=root.CobbleManifest;
})(globalThis);
