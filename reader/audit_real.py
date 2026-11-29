"""Read-only, real-save audit. Usage: audit_real.py WORLD PROFILE EXPORT_DIR REPORT_JSON."""
import hashlib
import json
from pathlib import Path
import sys
from reader import snapshot, validate, save_snapshot, inside
from nbt import decode

def hashes(world):
    result={}
    for p in sorted(world.rglob('*')):
        if p.is_file():
            if not inside(p,world):raise ValueError('Audit refused external symlink')
            with p.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
            result[p.relative_to(world).as_posix()]={'sha256':sha,'size':p.stat().st_size,'mtime_ns':p.stat().st_mtime_ns}
    return result

def main():
    world,profile,output,report=map(lambda s:Path(s).resolve(),sys.argv[1:5])
    if inside(report,profile) or inside(report,world):raise ValueError('Report must be outside Minecraft')
    before=hashes(world)
    doc=validate(snapshot(world,profile));first=save_snapshot(doc,output,[profile,world]);second=save_snapshot(validate(snapshot(world,profile)),output,[profile,world])
    after=hashes(world)
    result={'world_label':doc['world']['name']['value'],'minecraft':doc['world']['minecraft_version']['value'],'cobblemon':doc['world']['cobblemon_version']['value'],
            'observed_at':doc['observed_at'],'world_files_checked':len(before),'world_bytes_checked':sum(x['size'] for x in before.values()),'unchanged_all_world_files':before==after,'changed_files':[k for k in set(before)|set(after) if before.get(k)!=after.get(k)],'source_files':len(doc['sources']),'players_found':len(doc['players']),'second_read_history_additions':second['new_history_rows'],'in_game_visual_comparison':'not_run_game_closed','multiplayer_real':'not_available_single_uuid','players':[]}
    for i,(identifier,p) in enumerate(doc['players'].items(),1):
        result['players'].append({'anonymous_label':'player-'+str(i),'nickname_resolved':p['nickname']['status']=='available','party':[(x['species'],x['level'],x['slot']) for x in p['party']['value']['pokemon']] if p['party']['value'] else None,'pc':[(x['species'],x['level'],x['box'],x['slot']) for x in p['pc']['value']['pokemon']] if p['pc']['value'] else None,'indicators':{k:v['value'] for k,v in p['indicators'].items()},'availability':{k:p[k]['status'] for k in ['party','pc','pokedex']}})
    level=decode((world/'level.dat').read_bytes()).get('Data',{}).get('Player')
    host=doc['world']['host_uuid']
    if host and level and (world/'playerdata'/(host+'.dat')).exists():
        pd=decode((world/'playerdata'/(host+'.dat')).read_bytes())
        result['host_crosscheck']={k:pd.get(k)==level.get(k) for k in ['UUID','Pos','Dimension','Inventory','XpLevel']}
    report.write_text(json.dumps(result,ensure_ascii=True,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=True,indent=2))
    if before!=after or second['new_history_rows']!=0:raise SystemExit('Audit failed')

if __name__=='__main__':main()
