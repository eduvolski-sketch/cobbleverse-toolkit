import http.client
import json
from pathlib import Path
import sqlite3
import threading
import unittest
import test_reader as fixtures
P1, P2 = fixtures.P1, fixtures.P2
import reader
from server import Service, make_server

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.ReaderTests();self.fixture.setUp();self.fixture.player();self.service=Service([(self.fixture.world,self.fixture.profile)],self.fixture.output);self.key=next(iter(self.service.worlds))
    def tearDown(self):self.fixture.tearDown()
    def test_real_reader_integration_and_history(self):
        s=self.service.refresh(self.key);self.assertEqual(s['status'],'fresh');self.assertEqual(s['snapshot']['players'][P1]['indicators']['current_max_level']['value'],35);rows=self.service.history(self.key)['rows'];self.assertEqual(len(rows),1);self.assertEqual(set(rows[0]),{'player','nickname','observed_at','values'});self.assertEqual(set(rows[0]['values']),set(s['snapshot']['players'][P1]['indicators']))
    def test_existing_history_reused_without_duplicate(self):
        reader.save_snapshot(self.fixture.read(),self.fixture.output,[self.fixture.profile]);self.service.refresh(self.key);self.assertEqual(len(self.service.history(self.key)['rows']),1)
    def test_missing_file_keeps_last_success(self):
        first=self.service.refresh(self.key);next(self.fixture.world.glob('pokemon/pcstore/*/*.dat')).unlink();second=self.service.refresh(self.key);self.assertEqual(second['status'],'stale');self.assertEqual(first['last_success'],second['last_success']);self.assertEqual(second['snapshot'],first['snapshot']);self.assertEqual(len(self.service.history(self.key)['rows']),1)
    def test_partial_first_read_not_success(self):
        next(self.fixture.world.glob('pokedex/*/*.nbt')).unlink();s=self.service.refresh(self.key);self.assertEqual(s['status'],'partial');self.assertIsNone(s['last_success']);self.assertIsNone(s['snapshot']);self.assertIsNotNone(s['preview'])
    def test_one_global_read_at_a_time(self):
        self.service.lock.acquire()
        try:
            with self.assertRaises(BlockingIOError):self.service.refresh(self.key)
        finally:self.service.lock.release()
    def test_world_allowlist_rejects_path(self):
        with self.assertRaises(ValueError):self.service.refresh(str(self.fixture.world))
    def test_restart_restores_snapshot_as_saved_not_fresh(self):
        self.service.refresh(self.key);s=Service([(self.fixture.world,self.fixture.profile)],self.fixture.output).get(self.key);self.assertEqual(s['status'],'saved');self.assertIsNone(s['last_attempt'])
    def test_state_not_inside_public_root(self):
        from server import APP
        with self.assertRaises(ValueError):Service([],APP/'private-data')
    def test_two_players_and_two_worlds_isolated(self):
        self.fixture.player(P2);self.service.refresh(self.key);self.assertEqual(len(self.service.history(self.key)['rows']),2)
        other=self.fixture.profile/'saves'/'other';other.mkdir();service=Service([(other,self.fixture.profile)],self.fixture.output);key=next(iter(service.worlds));self.assertEqual(service.history(key)['rows'],[])
    def test_source_files_unchanged(self):
        before={str(p):p.read_bytes() for p in self.fixture.profile.rglob('*') if p.is_file()};self.service.refresh(self.key);self.assertEqual(before,{str(p):p.read_bytes() for p in self.fixture.profile.rglob('*') if p.is_file()})
    def test_http_security_and_loopback(self):
        server=make_server(self.service,0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();port=server.server_port;origin='http://127.0.0.1:'+str(port)
        def request(method,path,headers=None,body=None):
            c=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
            try:c.request(method,path,body=body,headers=headers or {});r=c.getresponse();return r.status,r.read(),dict(r.getheaders())
            finally:c.close()
        try:
            self.assertEqual(server.server_address[0],'127.0.0.1');code,body,_=request('GET','/api/session');self.assertEqual(code,200);token=json.loads(body)['token']
            self.assertEqual(request('GET','/api/state?world='+self.key)[0],403)
            self.assertEqual(request('GET','/api/session',{'Host':'evil.example'})[0],403)
            self.assertEqual(request('GET','/api/session',{'Origin':'https://evil.example'})[0],403)
            self.assertEqual(request('GET','/reader/reader.py')[0],404)
            self.assertEqual(request('GET','/../reader-private/progress.sqlite3')[0],404)
            self.assertEqual(request('GET','/admin.html')[0],200)
            headers={'X-Toolkit-Token':token,'Content-Type':'application/json','Origin':origin}
            self.assertEqual(request('POST','/api/refresh',headers,json.dumps({'world':self.key}))[0],200)
            self.assertEqual(request('POST','/api/refresh',{'X-Toolkit-Token':token},'{}')[0],403)
            code,body,headers=request('GET','/api/history?world='+self.key,{'X-Toolkit-Token':token});self.assertEqual(code,200);self.assertNotIn(b'pikachu',body);self.assertNotIn(b'Inventory',body);self.assertNotIn('Access-Control-Allow-Origin',headers)
        finally:server.shutdown();server.server_close();thread.join()

if __name__=='__main__':unittest.main()
