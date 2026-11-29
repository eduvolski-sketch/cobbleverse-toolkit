import copy
import gzip
import json
from pathlib import Path
import sqlite3
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib
from nbt import decode, NBTError
from reader import snapshot, validate, save_snapshot, storage, pokedex, indicators, uid, Sources, signature

P1='11111111-1111-4111-8111-111111111111'
P2='22222222-2222-4222-8222-222222222222'
M1='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'
M2='bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'
def string(s):
    b=s.encode();return struct.pack('>H',len(b))+b
def tag(v):
    if isinstance(v,dict):return 10
    if isinstance(v,list):return 9
    if isinstance(v,str):return 8
    if isinstance(v,float):return 6
    return 3
def payload(v):
    t=tag(v)
    if t==10:return b''.join(bytes([tag(x)])+string(k)+payload(x) for k,x in v.items())+b'\0'
    if t==9:
        typ=tag(v[0]) if v else 0
        return bytes([typ])+struct.pack('>i',len(v))+b''.join(payload(x) for x in v)
    if t==8:return string(v)
    return struct.pack('>d' if t==6 else '>i',v)
def nbt(v):return b'\x0a\x00\x00'+payload(v)
def mon(species='cobblemon:pikachu',level=20,identifier=M1):return {'UUID':identifier,'Species':species,'Level':level,'Shiny':0,'FormId':'normal'}
def dex(player=P1,records=None):return {'uuid':player,'speciesRecords':records if records is not None else {'cobblemon:pikachu':{'highestLevel':100,'formRecords':{'normal':{'knowledge':'OWNED'},'cosmetic':{'knowledge':'OWNED'}}}}}

class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name);self.profile=self.base/'instance';self.world=self.profile/'saves'/'fixture';self.world.mkdir(parents=True);self.output=self.base/'exports'
        self.write('level.dat',{'Data':{'LevelName':'Fixture','DataVersion':3955,'Version':{'Name':'1.21.1'}}})
        (self.profile/'usercache.json').write_text(json.dumps([{'uuid':P1,'name':'PlayerOne'}]))
    def tearDown(self):self.temp.cleanup()
    def write(self,path,data,raw=False):
        f=self.world/path;f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(data if raw else gzip.compress(nbt(data)))
        return f
    def player(self,identifier=P1):
        self.write('playerdata/'+identifier+'.dat',{'UUID':identifier,'Pos':[1.5,64.0,-20.0],'Dimension':'minecraft:overworld','Inventory':[]})
        self.write('pokemon/playerpartystore/'+identifier[:2]+'/'+identifier+'.dat',{'SlotCount':6,'Slot0':mon()})
        self.write('pokemon/pcstore/'+identifier[:2]+'/'+identifier+'.dat',{'BoxCount':1,'Box0':{'Slot2':mon('cobblemon:eevee',35,M2)}})
        self.write('pokedex/'+identifier[:2]+'/'+identifier+'.nbt',nbt(dex(identifier)),raw=True)
    def read(self):return validate(snapshot(self.world,self.profile))
    def test_nbt_gzip_zlib_uncompressed(self):
        original={'text':'Pokémon','value':20,'pos':[1.0,2.5,-3.0],'empty':{}}
        for b in [nbt(original),gzip.compress(nbt(original)),zlib.compress(nbt(original))]:self.assertEqual(decode(b),original)
    def test_nbt_arrays_and_numeric_tags(self):
        entries=b''
        for t,fmt,v in [(1,'b',-1),(2,'h',32000),(4,'q',2**40),(5,'f',1.5)]:entries+=bytes([t])+string('n'+str(t))+struct.pack('>'+fmt,v)
        entries+=b'\x0b'+string('ints')+struct.pack('>iii',2,-1,5)+b'\x0c'+string('longs')+struct.pack('>iq',1,2**40)+b'\x07'+string('bytes')+struct.pack('>i',2)+b'\x00\xff'
        result=decode(b'\x0a\0\0'+entries+b'\0');self.assertEqual(result['ints'],[-1,5]);self.assertEqual(result['longs'],[2**40]);self.assertEqual(result['bytes'],[0,255])
    def test_nbt_modified_utf8(self):
        b=b'\x0a\0\0\x08'+string('x')+b'\x00\x02\xc0\x80\x00';self.assertEqual(decode(b)['x'],'\0')
    def test_nbt_truncated_and_unknown(self):
        for b in [b'',b'\x0a\0\0\x01',b'\x0a\0\0\xff\0\0',nbt({})+b'x']:
            with self.assertRaises((ValueError,EOFError)):decode(b)
    def test_nbt_limits(self):
        b=b'\x0a\0\0\x09'+string('list')+b'\x01'+struct.pack('>i',500001)+b'\0'
        with self.assertRaises(NBTError):decode(b)
        deep={}
        for _ in range(66):deep={'a':deep}
        with self.assertRaises(NBTError):decode(nbt(deep))
    def test_two_players_separate_identity(self):
        self.player();self.player(P2);d=self.read();self.assertEqual(set(d['players']),{P1,P2});self.assertEqual(d['players'][P1]['nickname']['value'],'PlayerOne');self.assertIsNone(d['players'][P2]['nickname']['value'])
    def test_three_indicators_not_dex_historical_level(self):
        self.player();p=self.read()['players'][P1];m=p['indicators'];self.assertEqual([m[k]['value'] for k in ['captured_species_count','current_max_level','active_party_mean_level']],[1,35,20]);self.assertEqual(len(m),3)
    def test_dex_distinct_species_not_forms_or_capture_events(self):
        r=pokedex(dex(), 's',None,P1);self.assertEqual(r['value']['captured_species'],['cobblemon:pikachu'])
    def test_missing_dex_does_not_replace_captures_with_possession(self):
        self.player();next(self.world.glob('pokedex/*/*.nbt')).unlink();p=self.read()['players'][P1];self.assertIsNone(p['indicators']['captured_species_count']['value']);self.assertEqual(len(p['currently_owned_species']['value']),2)
    def test_empty_party_and_pc_have_no_level_zero(self):
        self.player();self.write('pokemon/playerpartystore/11/'+P1+'.dat',{'SlotCount':6});self.write('pokemon/pcstore/11/'+P1+'.dat',{'BoxCount':1,'Box0':{}});p=self.read()['players'][P1];self.assertEqual(p['party']['status'],'available');self.assertIsNone(p['indicators']['active_party_mean_level']['value']);self.assertIsNone(p['indicators']['current_max_level']['value'])
    def test_empty_available_dex_is_real_zero(self):
        self.player();self.write('pokedex/11/'+P1+'.nbt',dex(records={}));self.assertEqual(self.read()['players'][P1]['indicators']['captured_species_count']['value'],0)
    def test_partial_pokemon_invalid_level(self):
        self.player();self.write('pokemon/playerpartystore/11/'+P1+'.dat',{'SlotCount':6,'Slot0':mon(level=101)});p=self.read()['players'][P1];self.assertEqual(p['party']['status'],'partial');self.assertIsNone(p['indicators']['current_max_level']['value'])
    def test_missing_pc_does_not_claim_party_max_as_global(self):
        self.player();next(self.world.glob('pokemon/pcstore/*/*.dat')).unlink();m=self.read()['players'][P1]['indicators'];self.assertIsNone(m['current_max_level']['value']);self.assertEqual(m['active_party_mean_level']['value'],20)
    def test_truncated_file_preserved_no_old_fallback(self):
        self.player();f=next(self.world.glob('pokemon/playerpartystore/*/*.dat'));old=f.with_suffix('.dat.old');old.write_bytes(f.read_bytes());f.write_bytes(b'\x1f\x8btruncated');before=f.read_bytes();self.assertEqual(self.read()['players'][P1]['party']['status'],'unavailable');self.assertEqual(f.read_bytes(),before)
    def test_blocked_file_is_unavailable(self):
        with patch('reader.signature',side_effect=PermissionError('locked')):self.assertEqual(Sources(self.world,self.profile).read(self.world/'level.dat')[2],'PermissionError: locked')
    def test_changing_source_detected(self):
        source=Sources(self.world,self.profile);source.read(self.world/'level.dat');self.write('level.dat',{'Data':{}});self.assertFalse(source.unchanged())
    def test_changing_whole_snapshot_nulls_metrics(self):
        self.player()
        with patch('reader.Sources.unchanged',return_value=False):d=self.read()
        self.assertEqual(d['consistency']['state'],'changed-during-read');self.assertTrue(all(v['value'] is None for v in d['players'][P1]['indicators'].values()))
    def test_host_level_data_and_uuid_array(self):
        self.write('level.dat',{'Data':{'Player':{'UUID':P1,'Pos':[2.0,65.0,3.0],'Inventory':[]}}});d=self.read();self.assertEqual(d['players'][P1]['administrative']['position']['value'],[2.,65.,3.]);self.assertEqual(uid([0,0,0,1]),'00000000-0000-0000-0000-000000000001')
    def test_host_conflict_is_explicit(self):
        self.player();self.write('level.dat',{'Data':{'Player':{'UUID':P1,'Pos':[9.,65.,3.],'Inventory':[]}}});p=self.read()['players'][P1];self.assertEqual(p['administrative']['position']['status'],'partial')
    def test_stats_only_player_discovery(self):
        self.write('stats/'+P2+'.json',b'{"stats":{}}',raw=True);d=self.read();self.assertIn(P2,d['players']);self.assertIsNone(d['players'][P2]['indicators']['active_party_mean_level']['value'])
    def test_duplicate_player_files_not_arbitrarily_selected(self):
        self.player();self.write('pokemon/playerpartystore/'+P1+'.dat',{'SlotCount':6});self.assertEqual(self.read()['players'][P1]['party']['status'],'unavailable')
    def test_history_dedup_preserves_return_transition(self):
        self.player();doc=self.read();r=save_snapshot(doc,self.output,[self.profile]);self.assertEqual(r['new_history_rows'],1);self.assertEqual(save_snapshot(self.read(),self.output,[self.profile])['new_history_rows'],0)
        self.write('pokemon/playerpartystore/11/'+P1+'.dat',{'SlotCount':6,'Slot0':mon(level=25)});self.assertEqual(save_snapshot(self.read(),self.output,[self.profile])['new_history_rows'],1)
        self.write('pokemon/playerpartystore/11/'+P1+'.dat',{'SlotCount':6,'Slot0':mon(level=20)});self.assertEqual(save_snapshot(self.read(),self.output,[self.profile])['new_history_rows'],1)
        con=sqlite3.connect(self.output/'progress.sqlite3')
        try:self.assertEqual(con.execute('select count(*) from snapshots').fetchone()[0],3)
        finally:con.close()
    def test_output_cannot_be_inside_minecraft(self):
        self.player()
        with self.assertRaises(ValueError):save_snapshot(self.read(),self.world/'export',[self.profile])
        self.assertFalse((self.world/'export').exists())
    def test_contract_invalid_unknown_zero_and_versions(self):
        self.player();doc=self.read()
        for mutate in [lambda d:d.update(schema_version='2'),lambda d:d['players'][P1]['indicators']['current_max_level'].update(status='unavailable',value=0),lambda d:d['players'][P1]['indicators'].update(extra={})]:
            bad=copy.deepcopy(doc);mutate(bad)
            with self.assertRaises(ValueError):validate(bad)
    def test_sources_unchanged_after_real_reader_fixture(self):
        self.player();before={str(p):p.read_bytes() for p in self.profile.rglob('*') if p.is_file()};self.read();after={str(p):p.read_bytes() for p in self.profile.rglob('*') if p.is_file()};self.assertEqual(before,after)

if __name__=='__main__':unittest.main()
