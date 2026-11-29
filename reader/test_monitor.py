import json,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import test_reader as f
from server import Service
from session_monitor import Monitor,signature,intervals
from session_detection import Detector,command_profile,lock_state,windows_processes

class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.f=f.ReaderTests();self.f.setUp();self.f.player();self.s=Service([(self.f.world,self.f.profile)],self.f.output);self.key=next(iter(self.s.worlds));self.time=0
        self.obs={'state':'closed','world':None,'conclusive':True};owner=self
        class Fake:
            def observe(self,*args):return owner.obs
        self.m=Monitor(self.s,[self.f.profile],detector=Fake(),clock=lambda:self.time)
    def tearDown(self):self.m.stop();self.f.tearDown()
    def active(self,key=None,pid=1):self.obs={'state':'active','world':key or self.key,'conclusive':True,'session':[pid]}
    def advance(self,n):self.time+=n;self.m.tick()
    def first(self):self.active();self.m.tick();self.advance(10)
    def test_closed_no_read(self):self.m.tick();self.assertEqual(self.m.state,'closed');self.assertEqual(self.m.reads,0)
    def test_menu_waiting_no_read(self):self.obs['state']='waiting';self.m.tick();self.assertEqual(self.m.state,'waiting');self.assertEqual(self.m.reads,0)
    def test_enter_wait_for_stable_save(self):self.active();self.m.tick();self.assertEqual(self.m.state,'saving');self.assertEqual(self.m.reads,0);self.advance(10);self.assertEqual(self.m.state,'active');self.assertEqual(self.m.reads,1)
    def test_default_intervals(self):self.assertEqual((self.m.session_seconds,self.m.read_seconds),(10,60))
    def test_unchanged_skips_full_reader_and_timestamp(self):self.first();stamp=self.s.get(self.key)['last_success'];self.advance(60);self.assertEqual(self.m.reads,1);self.assertEqual(self.m.state,'saving');self.assertEqual(self.s.get(self.key)['last_success'],stamp);self.assertTrue(self.m.status()['stale'])
    def test_change_reads_and_history_deduplicates_relevant_metrics(self):
        self.first();path=self.f.world/'stats'/ (f.P1+'.json');path.parent.mkdir();path.write_text('{"stats":{}}');self.advance(60);self.advance(10);self.assertEqual(self.m.reads,2);self.assertEqual(len(self.s.history(self.key)['rows']),1)
    def test_level_change_appends_real_observation(self):
        self.first();self.f.write('pokemon/playerpartystore/11/'+f.P1+'.dat',{'SlotCount':6,'Slot0':f.mon(level=40)});self.advance(60);self.advance(10);self.assertEqual(len(self.s.history(self.key)['rows']),2)
    def test_world_exit_one_final_read(self):self.first();self.obs={'state':'waiting','world':None,'conclusive':True};self.advance(10);self.assertEqual(self.m.state,'world_closed');self.assertEqual(self.m.final_result,'success');self.assertEqual(self.m.reads,2);self.advance(10);self.assertEqual(self.m.reads,2)
    def test_process_exit_final_and_closed_next_cycle(self):self.first();self.obs={'state':'closed','world':None,'conclusive':True};self.advance(10);self.assertIsNone(self.m.current);self.advance(10);self.assertEqual(self.m.state,'closed')
    def test_switch_world_final_and_isolation(self):
        self.first();world=self.f.profile/'saves/second';world.mkdir();key=self.s.register_world(world,self.f.profile);self.active(key);self.advance(10);self.assertEqual(self.m.current,key);self.assertEqual(self.m.reads,2);self.assertEqual(self.s.history(key)['rows'],[]);self.assertEqual(len(self.s.history(self.key)['rows']),1)
    def test_process_restart_same_world_gets_final_read(self):self.first();self.active(pid=2);self.advance(10);self.assertEqual(self.m.reads,2);self.assertEqual(self.m.state,'saving')
    def test_inconclusive_pauses_without_false_close(self):self.first();self.obs={'state':'identifying','world':None,'conclusive':False};self.advance(60);self.assertEqual(self.m.current,self.key);self.assertEqual(self.m.reads,1);self.assertTrue(self.m.status()['stale'])
    def test_missing_file_retains_valid_snapshot(self):
        self.first();old=self.s.get(self.key)['snapshot'];next(self.f.world.glob('pokemon/pcstore/*/*.dat')).unlink();self.advance(60);self.advance(10);self.assertEqual(self.m.state,'failed');self.assertEqual(self.s.get(self.key)['snapshot'],old)
    def test_concurrent_reader_skips(self):
        self.active();self.m.tick();self.s.lock.acquire()
        try:self.advance(10);self.assertEqual(self.m.reads,0)
        finally:self.s.lock.release()
    def test_config_validation_and_private_persistence(self):
        self.m.configure(5,30,self.key);data=json.loads((self.f.output/'monitor-config.json').read_text());self.assertEqual(data['read_seconds'],30);self.assertNotIn('manual',data);self.assertEqual(self.m.manual,self.key)
        for args in [(0,60),(10,-1),(True,60),(1.5,60),(10,86401)]:
            with self.assertRaises(ValueError):intervals(*args)
        with self.assertRaises(ValueError):self.m.configure(10,60,'outside')
    def test_stop_final_once_no_orphan_thread(self):
        self.first();self.m.start();self.m.stop();self.assertFalse(self.m.thread.is_alive());self.assertIsNone(self.m.current);self.assertEqual(self.m.final_result,'success');reads=self.m.reads;self.m.stop();self.assertEqual(self.m.reads,reads)
    def test_original_files_unchanged(self):
        before={str(p):p.read_bytes() for p in self.f.profile.rglob('*') if p.is_file()};self.first();self.m.stop();after={str(p):p.read_bytes() for p in self.f.profile.rglob('*') if p.is_file()};self.assertEqual(before,after)
    def test_new_world_discovered_without_restart(self):
        self.f.write('../new/level.dat',{'Data':{'Version':{'Name':'1.21.1'}}});self.m.tick();self.assertEqual(len(self.s.worlds),2)
    def test_snapshot_restart_restores_history(self):self.first();again=Service([(self.f.world,self.f.profile)],self.f.output);self.assertEqual(again.get(self.key)['status'],'saved');self.assertEqual(len(again.history(self.key)['rows']),1)
    def test_stat_failure_does_not_update_timestamp(self):
        self.first();stamp=self.s.get(self.key)['last_success']
        with patch('session_monitor.signature',side_effect=PermissionError):self.advance(60)
        self.assertEqual(self.m.state,'failed');self.assertEqual(self.s.get(self.key)['last_success'],stamp)

class DetectionTests(unittest.TestCase):
    def setUp(self):self.temp=tempfile.TemporaryDirectory();self.profile=Path(self.temp.name).resolve();self.worlds={'one':{'profile':self.profile,'path':self.profile/'saves/one'},'two':{'profile':self.profile,'path':self.profile/'saves/two'}}
    def tearDown(self):self.temp.cleanup()
    def detector(self,locks,known=True,running=True):return Detector([self.profile],lambda:{'known':known,'profiles':{str(self.profile):[12]} if running else {},'reason':None},lambda p:locks.get(p.parent.name,'free'))
    def test_lock_existence_alone_never_active(self):self.assertEqual(self.detector({'one':'locked'},running=False).observe(self.worlds)['state'],'closed')
    def test_unique_lock_with_matching_process(self):self.assertEqual(self.detector({'one':'locked'}).observe(self.worlds)['world'],'one')
    def test_two_locks_require_manual_choice(self):d=self.detector({'one':'locked','two':'locked'});self.assertEqual(d.observe(self.worlds)['state'],'identifying');self.assertEqual(d.observe(self.worlds,'two')['world'],'two')
    def test_free_lock_manual_cannot_fake_active_session(self):self.assertEqual(self.detector({}).observe(self.worlds,'one')['state'],'waiting')
    def test_access_denied_not_assumed_active(self):self.assertEqual(self.detector({'one':'unknown'}).observe(self.worlds)['state'],'identifying')
    def test_unknown_process_not_reported_closed(self):self.assertEqual(self.detector({},known=False,running=False).observe(self.worlds)['state'],'identifying')
    def test_unrelated_java_or_profile_not_active(self):d=Detector([self.profile],lambda:{'known':True,'profiles':{str(self.profile/'other'):[1]}},lambda p:'locked');self.assertEqual(d.observe(self.worlds)['state'],'closed')
    def test_parser_quoted_profile_not_tokens(self):
        cmd='java net.fabricmc.loader.impl.launch.knot.KnotClient --gameDir "'+str(self.profile)+'" --accessToken SECRET';self.assertEqual(command_profile(cmd),self.profile);self.assertIsNone(command_profile('java OtherApp --gameDir "'+str(self.profile)+'"'))
    @unittest.skipUnless(os.name=='nt','Windows only')
    def test_native_locked_byte_read_only(self):
        import msvcrt
        p=self.profile/'session.lock';p.write_bytes(b'abc');before=p.stat();self.assertEqual(lock_state(p),'free')
        with p.open('r+b') as stream:
            msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
            try:self.assertEqual(lock_state(p),'locked')
            finally:stream.seek(0);msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
        self.assertEqual(p.read_bytes(),b'abc');self.assertEqual(p.stat().st_mtime_ns,before.st_mtime_ns)
    def test_manual_locked_world_with_unavailable_process_details(self):
        d=self.detector({'one':'locked'},known=False,running=False);self.assertEqual(d.observe(self.worlds,'one')['world'],'one')
    def test_manual_locked_world_after_process_probe_failure(self):
        def unavailable():raise OSError('Unavailable')
        d=Detector([self.profile],unavailable,lambda p:'locked');self.assertEqual(d.observe(self.worlds,'one')['world'],'one')
    def test_custom_java_manual_exit_waits_not_closed(self):
        d=Detector([self.profile],lambda:{'known':True,'profiles':{},'java_count':1},lambda p:'free');self.assertEqual(d.observe(self.worlds,'one')['state'],'waiting')
    def test_stale_log_cannot_activate(self):
        (self.profile/'logs').mkdir();(self.profile/'logs/latest.log').write_text('Starting integrated minecraft server version 1.21.1');self.assertEqual(self.detector({},running=False).observe(self.worlds)['state'],'closed')

if __name__=='__main__':unittest.main()
