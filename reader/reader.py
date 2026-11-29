"""Cobbleverse read-only adapter. No Minecraft libraries, network or writes to saves."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import uuid
import zipfile
import zlib
from nbt import decode, MAX_BYTES

SCHEMA='cobbleverse.readonly.snapshot/1.0'
UUID_RE=re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
SPECIES=re.compile(r'^[a-z0-9_.-]+:[a-z0-9_./-]+$')
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def canonical(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def field(value=None,status=None,reason=None,sources=None):
    return {'status':status or ('available' if value is not None else 'unavailable'),'value':value,'reason':reason,'sources':sources or []}
def uid(value):
    try:
        if isinstance(value,list) and len(value)==4 and all(type(x) is int for x in value):return str(uuid.UUID(int=sum((x&0xffffffff) << (32*(3-i)) for i,x in enumerate(value))))
        if isinstance(value,str) and UUID_RE.fullmatch(value):return str(uuid.UUID(value))
    except (ValueError,TypeError):pass
    return None
def inside(path,root):return path.resolve().is_relative_to(root.resolve())
def signature(p):
    st=p.stat();return st.st_size,st.st_mtime_ns,st.st_ino

def world_identity(world):
    return 'local-'+hashlib.sha256(os.path.normcase(str(Path(world).resolve())).encode()).hexdigest()[:24]

class Sources:
    def __init__(self,world,profile):self.world=world;self.profile=profile;self.items=[];self.checks=[]
    def read(self,path,kind='nbt',scope='world'):
        root=self.world if scope=='world' else self.profile
        source={'id':'s'+str(len(self.items)+1),'scope':scope,'path':str(path.relative_to(root)).replace('\\','/'),'format':kind,'read_at':now()}
        self.items.append(source)
        try:
            if not inside(path,root):raise ValueError('Link aponta para fora da origem permitida')
            for attempt in range(2):
                before=signature(path)
                if before[0]>MAX_BYTES:raise ValueError('Arquivo acima de 32 MiB')
                with path.open('rb') as f:data=f.read(MAX_BYTES+1)
                after=signature(path)
                if before==after and len(data)==after[0]:break
            else:raise OSError('Arquivo mudou durante a leitura')
            source.update(size=len(data),sha256=hashlib.sha256(data).hexdigest(),mtime_ns=after[1])
            source['compression']='gzip' if data[:2]==b'\x1f\x8b' else 'zlib' if kind=='nbt' and data[:1]==b'\x78' else 'none'
            self.checks.append((path,after,source['sha256']))
            result=decode(data) if kind=='nbt' else json.loads(data.decode('utf-8-sig'))
            # Reject non-finite numbers and malformed JSON values before exporting.
            canonical(result)
            source['status']='available'
            return result,source['id'],None
        except (OSError,ValueError,EOFError,RecursionError,zlib.error) as e:
            source.update(status='unavailable',error=type(e).__name__+': '+str(e))
            return None,source['id'],source['error']
    def unchanged(self):
        for path,sig,sha in self.checks:
            try:
                if signature(path)!=sig or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:return False
            except OSError:return False
        return True

def pokemon(raw,slot,box=None):
    if not isinstance(raw,dict):return None
    species=raw.get('Species');level=raw.get('Level')
    valid_species=isinstance(species,str) and bool(SPECIES.fullmatch(species))
    valid_level=type(level) is int and 1<=level<=100
    return {'uuid':uid(raw.get('UUID')),'species':species if valid_species else None,'level':level if valid_level else None,
            'slot':slot,'box':box,'form':raw.get('FormId'),'shiny':bool(raw['Shiny']) if raw.get('Shiny') in (0,1) else None,
            'details':{k:raw[k] for k in ['Nickname','Nature','Ability','Gender','IVs','EVs','MoveSet','Health','Experience','CaughtBall'] if k in raw},
            'status':'available' if valid_species and valid_level and uid(raw.get('UUID')) else 'partial'}

def storage(raw,source,error,pc=False):
    if raw is None:return field(reason=error,sources=[source])
    if not isinstance(raw,dict):return field(reason='Raiz inválida',sources=[source])
    records=[];problems=[]
    size=raw.get('BoxCount' if pc else 'SlotCount')
    if type(size) is not int or not 0<=size<=(1000 if pc else 6):return field(reason='Contagem do armazenamento ausente/incompatível',sources=[source])
    containers=[]
    if pc:
        for key,val in raw.items():
            if re.fullmatch(r'Box\d+',key):
                index=int(key[3:])
                if index>=size or not isinstance(val,dict):problems.append('Caixa inválida: '+key)
                else:containers.append((index,val))
        if len(containers)!=size:problems.append('Caixas declaradas ausentes')
        if raw.get('BackupStore'):problems.append('BackupStore não vazio: não incluído como posse ativa')
    else:containers=[(None,raw)]
    for box,contents in containers:
        for key,val in contents.items():
            if re.fullmatch(r'Slot\d+',key):
                slot=int(key[4:])
                if slot>=(30 if pc else size):problems.append('Slot fora do intervalo: '+key);continue
                mon=pokemon(val,slot,box)
                if mon:records.append(mon)
                if mon is None or mon['status']!='available':problems.append('Pokémon incompleto em '+key)
    ids=[m['uuid'] for m in records if m['uuid']]
    if len(ids)!=len(set(ids)):problems.append('UUID Pokémon duplicado no armazenamento')
    records.sort(key=lambda m:(m['box'] or 0,m['slot']))
    return field({'capacity':size,'pokemon':records},'partial' if problems else 'available','; '.join(problems) or None,[source])

def pokedex(raw,source,error,player_id):
    if raw is None:return field(reason=error,sources=[source])
    if not isinstance(raw,dict) or not isinstance(raw.get('speciesRecords'),dict):return field(reason='speciesRecords ausente/inválido',sources=[source])
    problems=[];captured=[]
    if uid(raw.get('uuid'))!=player_id:problems.append('UUID da Pokédex ausente ou divergente')
    for species,record in raw['speciesRecords'].items():
        forms=record.get('formRecords') if isinstance(record,dict) else None
        if not SPECIES.fullmatch(species) or not isinstance(forms,dict) or not forms:problems.append('Registro de espécie incompleto');continue
        known=[]
        for f in forms.values():
            knowledge=f.get('knowledge') if isinstance(f,dict) else None
            if knowledge not in ['NONE','SEEN','OWNED']:problems.append('Estado de conhecimento não suportado')
            known.append(knowledge)
        if 'OWNED' in known:captured.append(species)
    return field({'captured_species':sorted(set(captured)),'records':raw['speciesRecords']},'partial' if problems else 'available','; '.join(sorted(set(problems))) or None,[source])

def indicators(party,pc,dex):
    captured=field(len(dex['value']['captured_species'])) if dex['status']=='available' else field(reason='Pokédex indisponível/incompleta; posse atual não substitui capturas')
    captured['sources']=dex['sources']
    p=party['value']['pokemon'] if party['value'] else []
    c=pc['value']['pokemon'] if pc['value'] else []
    both=party['status']==pc['status']=='available'
    ids=[m['uuid'] for m in p+c]
    if len(ids)!=len(set(ids)):both=False
    levels=[m['level'] for m in p+c if m['level'] is not None]
    maximum=field(max(levels)) if both and levels else field(reason='Equipe/PC incompletos, duplicados ou sem Pokémon')
    average=field(sum(m['level'] for m in p)/len(p)) if party['status']=='available' and p else field(reason='Equipe indisponível/incompleta ou vazia; média indefinida')
    maximum['sources']=party['sources']+pc['sources'];average['sources']=party['sources']
    owned=field(sorted({m['species'] for m in p+c if m['species']}),'available' if both else 'partial','Diagnóstico de posse atual; não é o indicador de capturas',party['sources']+pc['sources'])
    return {'captured_species_count':captured,'current_max_level':maximum,'active_party_mean_level':average},owned

def snapshot(world,profile=None,world_id=None):
    world=Path(world).resolve();profile=Path(profile).resolve() if profile else world.parent
    if not world.is_dir():raise ValueError('Selecione uma pasta de mundo existente')
    if world_id and not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',world_id):raise ValueError('world-id inválido')
    sources=Sources(world,profile);start=now()
    level,ls,le=sources.read(world/'level.dat')
    data=level.get('Data',{}) if isinstance(level,dict) else {}
    settings,settings_source,settings_error=sources.read(profile/'config/cobblemon/main.json','json','profile')
    settings={k:settings[k] for k in ['lastSavedVersion','storageFormat','savePokemonToWorld','pokemonSaveIntervalSeconds'] if k in settings} if isinstance(settings,dict) else None
    versions={}
    # JAR metadata only. Do not execute mods or assume the instance matches the save.
    moddir=profile/'mods'
    if moddir.is_dir():
        for jar in moddir.glob('*[Cc]obblemon*.jar'):
            try:
                if not inside(jar,profile):continue
                with zipfile.ZipFile(jar) as z:
                    if z.getinfo('fabric.mod.json').file_size>1024*1024:continue
                    meta=json.loads(z.read('fabric.mod.json'))
                    if meta.get('id')=='cobblemon':versions[jar.name]=meta.get('version')
            except (OSError,ValueError,KeyError,zipfile.BadZipFile):pass
    players=set();locations={};discovery_errors=[]
    for folder,suffix in [('playerdata','.dat'),('stats','.json'),('advancements','.json'),('pokemon/playerpartystore','.dat'),('pokemon/pcstore','.dat'),('pokedex','.nbt'),('cobblemonplayerdata','.json')]:
        base=world/folder
        try:
            for f in base.rglob('*'+suffix):
                player_id=uid(f.stem)
                if player_id and f.is_file():players.add(player_id);locations.setdefault((folder,player_id),[]).append(f)
        except OSError as e:discovery_errors.append(folder+': '+str(e))
    host=data.get('Player');host_id=uid(host.get('UUID')) if isinstance(host,dict) else None
    if host_id:players.add(host_id)
    cache,cs,ce=sources.read(profile/'usercache.json','json','profile');names={}
    if isinstance(cache,list):
        for entry in cache:
            if isinstance(entry,dict) and uid(entry.get('uuid')) and isinstance(entry.get('name'),str):names.setdefault(uid(entry['uuid']),set()).add(entry['name'])
    def load(folder,player_id,suffix,kind='nbt'):
        found=locations.get((folder,player_id),[])
        if len(found)>1:return None,'discovery','Múltiplos arquivos para o mesmo UUID; nenhum escolhido'
        target=found[0] if found else world/folder/(player_id[:2] if folder not in ['playerdata','stats','advancements'] else '')/(player_id+suffix)
        return sources.read(target,kind)
    result={}
    for player_id in sorted(players):
        party=storage(*load('pokemon/playerpartystore',player_id,'.dat'))
        pc=storage(*load('pokemon/pcstore',player_id,'.dat'),pc=True)
        dex=pokedex(*load('pokedex',player_id,'.nbt'),player_id)
        raw,ps,pe=load('playerdata',player_id,'.dat')
        player_source='playerdata'
        host_conflicts=[]
        if player_id==host_id:
            if isinstance(raw,dict):host_conflicts=[k for k in ['Pos','Dimension','Inventory','EnderItems','XpLevel','Health','playerGameType'] if raw.get(k)!=host.get(k)]
            raw=host;ps=ls;pe=None;player_source='level.dat/Data/Player (host integrado; comparado com playerdata quando disponível)'
        admin={}
        if isinstance(raw,dict) and uid(raw.get('UUID'))!=player_id:raw=None;pe='UUID interno divergente/ausente'
        for target,key in [('position','Pos'),('dimension','Dimension'),('inventory','Inventory'),('ender_inventory','EnderItems'),('experience_level','XpLevel'),('health','Health'),('gamemode','playerGameType')]:
            val=raw.get(key) if isinstance(raw,dict) else None
            admin[target]=field(val,status='partial' if key in host_conflicts else None,reason='Divergência entre level.dat e playerdata: usado level.dat do host' if key in host_conflicts else pe if val is None else None,sources=[ps])
        stats,ss,se=load('stats',player_id,'.json','json');adv,ads,ae=load('advancements',player_id,'.json','json');cdata,cds,cde=load('cobblemonplayerdata',player_id,'.json','json')
        if isinstance(cdata,dict) and uid(cdata.get('uuid'))!=player_id:cdata=None;cde='UUID de cobblemonplayerdata ausente/divergente'
        admin['stats']=field(stats if isinstance(stats,dict) else None,reason=se,sources=[ss]);admin['advancements']=field(adv if isinstance(adv,dict) else None,reason=ae,sources=[ads]);admin['cobblemon_player_data']=field(cdata if isinstance(cdata,dict) else None,reason=cde,sources=[cds])
        metrics,owned=indicators(party,pc,dex)
        matches=sorted(names.get(player_id,set()))
        result[player_id]={'uuid':player_id,'nickname':field(matches[0] if len(matches)==1 else None,reason='usercache é cache local, não autenticação; aliases: '+', '.join(matches),sources=[cs]),'party':party,'pc':pc,'pokedex':dex,'administrative':admin,'player_data_source':player_source,'indicators':metrics,'currently_owned_species':owned}
    consistent=sources.unchanged()
    if not consistent:
        for player in result.values():
            for key in player['indicators']:player['indicators'][key]=field(reason='Arquivos mudaram durante o conjunto da leitura')
    return {'schema_version':SCHEMA,'producer':{'name':'Cobbleverse Toolkit reader','version':'1.4A','adapter':'local-files'},'observed_at':start,'finished_at':now(),
            'world':{'id':world_id or world_identity(world),'identity_method':'supplied' if world_id else 'canonical-path-hash','name':field(data.get('LevelName'),reason=le,sources=[ls]),'minecraft_version':field(data.get('Version',{}).get('Name'),reason=le,sources=[ls]),'data_version':field(data.get('DataVersion'),sources=[ls]),'cobblemon_version':field(next(iter(versions.values())) if len(versions)==1 else None,reason='Metadado do JAR da instalação; não versão histórica do save'),'storage_settings':field(settings,reason=settings_error,sources=[settings_source]),'mod_files':versions,'host_uuid':host_id},
            'consistency':{'state':'stable-files-non-atomic' if consistent else 'changed-during-read','discovery_errors':discovery_errors,'note':'Arquivos conferidos duas vezes; leitura não é transação do jogo nem inclui estado em memória.'},'sources':sources.items,'players':result}

def validate(doc):
    if not isinstance(doc,dict):raise ValueError('Envelope deve ser objeto')
    if doc.get('schema_version')!=SCHEMA:raise ValueError('Versão do contrato não suportada')
    if not isinstance(doc.get('world'),dict) or not isinstance(doc['world'].get('id'),str) or not isinstance(doc.get('players'),dict):raise ValueError('Mundo/jogadores inválidos')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',doc['world']['id']):raise ValueError('Identidade do mundo inválida')
    for key in ['observed_at','finished_at']:
        if not isinstance(doc.get(key),str) or dt.datetime.fromisoformat(doc[key]).utcoffset() is None:raise ValueError('Horário ISO com timezone exigido')
    if not isinstance(doc.get('sources'),list) or not isinstance(doc.get('producer'),dict) or not isinstance(doc.get('consistency'),dict):raise ValueError('Proveniência obrigatória')
    for key,p in doc['players'].items():
        if not isinstance(p,dict):raise ValueError('Jogador deve ser objeto')
        if uid(key)!=key or p.get('uuid')!=key:raise ValueError('UUID inválido')
        for field_name in ['nickname','party','pc','pokedex','currently_owned_species']:
            f=p.get(field_name)
            if not isinstance(f,dict) or f.get('status') not in ['available','partial','unavailable'] or 'value' not in f or not isinstance(f.get('sources'),list):raise ValueError('Campo sem disponibilidade: '+field_name)
            if f['status']=='unavailable' and f['value'] is not None:raise ValueError('Indisponível deve conter null')
        if set(p.get('indicators',{}))!={'captured_species_count','current_max_level','active_party_mean_level'}:raise ValueError('Exatamente três indicadores são exigidos')
        for name,m in p['indicators'].items():
            if not isinstance(m,dict):raise ValueError('Indicador deve ser objeto')
            if m.get('status') not in ['available','partial','unavailable']:raise ValueError('Disponibilidade inválida')
            if m['status']!='available' and m.get('value') is not None:raise ValueError('Indicador desconhecido deve ser null')
            if m['status']=='available':
                v=m.get('value')
                if type(v) not in [int,float] or not math.isfinite(v) or (name=='captured_species_count' and (type(v) is not int or v<0)) or (name!='captured_species_count' and not 1<=v<=100):raise ValueError('Valor do indicador inválido')
    canonical(doc)
    return doc

def save_snapshot(doc,output,protected):
    """Transactional history, outside all source roots. Never overwrites an export."""
    validate(doc);output=Path(output).resolve()
    if any(inside(output,Path(root)) for root in protected):raise ValueError('Saída deve ficar fora da instalação e do mundo Minecraft')
    if any(p.name=='.minecraft' or (p/'level.dat').is_file() or (p/'mods').is_dir() for p in [output,*output.parents]):raise ValueError('Destino está dentro de outra instalação/mundo reconhecível; escolha uma pasta externa')
    output.mkdir(parents=True,exist_ok=True)
    dbpath=output/'progress.sqlite3'
    if dbpath.is_symlink():raise ValueError('Banco não pode ser link simbólico')
    con=sqlite3.connect(dbpath)
    try:
        con.execute('CREATE TABLE IF NOT EXISTS snapshots (world TEXT, player TEXT, observed_at TEXT, fingerprint TEXT, payload TEXT, PRIMARY KEY(world,player,observed_at))')
        con.execute('BEGIN IMMEDIATE');added=0
        for player_id,p in doc['players'].items():
            payload={'schema_version':SCHEMA,'world_id':doc['world']['id'],'player_uuid':player_id,'observed_at':doc['observed_at'],'indicators':p['indicators']}
            semantic={k:{'status':v['status'],'value':v['value'],'reason':v['reason']} for k,v in p['indicators'].items()};fingerprint=digest(semantic)
            previous=con.execute('SELECT fingerprint FROM snapshots WHERE world=? AND player=? ORDER BY rowid DESC LIMIT 1',(doc['world']['id'],player_id)).fetchone()
            if previous and previous[0]==fingerprint:continue
            con.execute('INSERT INTO snapshots VALUES (?,?,?,?,?)',(doc['world']['id'],player_id,doc['observed_at'],fingerprint,canonical(payload)));added+=1
        # Content-addressed export ignores observation timestamps but includes file hashes/data.
        export_id=digest({'world':doc['world']['id'],'players':doc['players'],'source_hashes':[s.get('sha256') for s in doc['sources']],'consistency':doc['consistency']})
        path=output/('snapshot-'+export_id+'.json')
        try:
            with path.open('x',encoding='utf-8') as f:json.dump(doc,f,ensure_ascii=True,indent=2,allow_nan=False)
        except FileExistsError:
            if path.is_symlink():raise ValueError('Exportação não pode ser link simbólico')
            old=json.loads(path.read_text(encoding='utf-8'));validate(old)
        con.commit()
        return {'file':str(path),'new_history_rows':added,'history':str(dbpath)}
    except BaseException:con.rollback();raise
    finally:con.close()

def main():
    parser=argparse.ArgumentParser(description='Leitor local somente leitura; exporta fora do Minecraft.')
    parser.add_argument('--world',type=Path);parser.add_argument('--profile',type=Path);parser.add_argument('--world-id');parser.add_argument('--output',type=Path);parser.add_argument('--list-worlds',action='store_true')
    args=parser.parse_args()
    if args.list_worlds:
        base=args.profile or Path(os.getenv('APPDATA',''))/'ModrinthApp/profiles'
        worlds=sorted(base.glob('saves/*/level.dat')) if args.profile else sorted(base.glob('*/saves/*/level.dat'))
        print(json.dumps([str(f.parent) for f in worlds],ensure_ascii=True,indent=2));return
    if not args.world:
        import tkinter as tk
        from tkinter import filedialog
        root=tk.Tk();root.withdraw();chosen=filedialog.askdirectory(title='Selecione a pasta do mundo (somente leitura)');root.destroy()
        if not chosen:return
        args.world=Path(chosen)
    profile=args.profile
    if profile is None:
        profile=args.world.parent.parent if args.world.parent.name=='saves' else args.world.parent
    doc=validate(snapshot(args.world,profile,args.world_id))
    if args.output:print(json.dumps(save_snapshot(doc,args.output,[args.world,profile]),indent=2))
    else:print(json.dumps(doc,ensure_ascii=True,indent=2))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,sqlite3.Error) as exc:raise SystemExit('Leitura interrompida com segurança: '+str(exc))
