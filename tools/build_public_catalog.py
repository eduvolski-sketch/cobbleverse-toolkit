from pathlib import Path
import json,zipfile,hashlib,re,sys
jar=Path(sys.argv[1]);repo=Path(sys.argv[2]);z=zipfile.ZipFile(jar)
meta=json.loads(z.read('fabric.mod.json'));assert meta['version']=='1.8.4+1.21.1';assert meta['license']=='MPL-2.0'
source={'file':jar.name,'sha256':hashlib.sha256(jar.read_bytes()).hexdigest(),'license':'MPL-2.0','url':'https://gitlab.com/cable-mc/cobblemon/-/tree/main/common/src/main/resources/data/cobblemon'}
keys=['name','nationalPokedexNumber','implemented','labels','primaryType','secondaryType','baseStats','abilities','evolutions','aspects','drops','battleOnly']
species=[];spawns={};presets={};tags={}
for n in z.namelist():
 if n.startswith('data/cobblemon/spawn_pool_world/') and n.endswith('.json'):
  d=json.loads(z.read(n))
  if d.get('enabled') is False:continue
  for rule in d.get('spawns',[]):
   sid=rule.get('pokemon','').split(' ')[0].removeprefix('cobblemon:');refs=rule.get('condition',{}).get('biomes',[])
   spawns.setdefault(sid,[]).append({'source':jar.name,'path':n,'rule':rule,'biomes':[b for b in refs if not b.startswith('#')],'biomeRefs':refs,'neededInstalledMods':d.get('neededInstalledMods',[]),'neededUninstalledMods':d.get('neededUninstalledMods',[])})
 elif n.startswith('data/cobblemon/spawn_detail_presets/') and n.endswith('.json'):presets['cobblemon:'+n.split('/spawn_detail_presets/')[1][:-5]]={'source':jar.name,'data':json.loads(z.read(n))}
for n in z.namelist():
 if n.startswith('data/cobblemon/species/') and n.endswith('.json'):
  d=json.loads(z.read(n));sid=Path(n).stem;generation=next((int(re.match(r'gen(\d+)',x)[1]) for x in d.get('labels',[]) if re.match(r'gen(\d+)',x)),None)
  drops=d.get('drops',{});resources=sorted(set(e['item'] for e in drops.get('entries',[]) if e.get('item')))
  species.append({'id':sid,'number':d['nationalPokedexNumber'],'name':d['name'],'generation':generation,'types':[d[k] for k in ['primaryType','secondaryType'] if d.get(k)],'stats':d['baseStats'],'abilities':d.get('abilities',[]),'implemented':d.get('implemented'),'evolutions':d.get('evolutions',[]),'forms':[{k:f[k] for k in keys if k in f} for f in d.get('forms',[])],'spawns':spawns.get(sid,[]),'upstreamSpawns':spawns.get(sid,[]),'pasture':{'resources':resources,'status':'Itens de drop do JAR base: candidatos à verificação, não produção confirmada. Configuração do modpack não distribuída.','rawDrops':drops,'source':jar.name},'variants':[],'patches':[],'source':jar.name,'path':n,'coverage':'partial'})
species.sort(key=lambda r:r['number']);assert len(species)==1025
counts={'species':len(species),'complete':0,'partial':len(species),'unavailable':0,'implemented':sum(r['implemented'] is True for r in species),'notImplemented':sum(r['implemented'] is False for r in species),'withSpawns':sum(bool(r['spawns']) for r in species),'spawnRules':sum(len(r['spawns']) for r in species),'withRegionalForms':sum(any(any(a in ['alolan','galarian','hisuian','paldean'] for a in f.get('aspects',[])) for f in r['forms']) for r in species)}
data={'meta':{'version':meta['version'],'date':'2026-11-29','scope':'Public distribution: Cobblemon core only; no Cobbleverse overrides, local configuration or other mod data.','counts':counts,'pastureConfig':{'filter':{'mode':'unknown','items':[]},'drops':{'per_hour':None},'friendship':{'max_bonus':None},'anti_lag':{'max_items_nearby':None}},'pastureOverrides':{},'globalPacks':{},'addonSpeciesOutsideCore':[],'sources':[source],'mods':[{'id':'cobblemon','name':'Cobblemon','version':meta['version'],'file':jar.name}],'biomes':sorted(set(b for s in species for p in s['spawns'] for b in p['biomes'])),'presets':presets},'species':species}
header='// SPDX-License-Identifier: MPL-2.0\n// Derived from Cobblemon 1.8.4 species/spawn data; see THIRD-PARTY-NOTICES.md.\n'
(repo/'js/pokedex-data.js').write_text(header+'(function(r){const data='+json.dumps(data,ensure_ascii=False,indent=2)+';r.PokedexData=data;if(typeof module!=="undefined"&&module.exports)module.exports=data;})(globalThis);\n',encoding='utf-8')
(repo/'js/economy-data.js').write_text('// SPDX-License-Identifier: MIT\n(function(r){r.EconomyData={date:"2026-11-29",mods:[],sources:[],prices:[]};if(typeof module!=="undefined")module.exports=r.EconomyData;})(globalThis);\n',encoding='utf-8')
print(json.dumps(counts))
