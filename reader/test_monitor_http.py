import http.client,json,threading,unittest
import test_reader as fixtures
from server import Service,make_server
from session_monitor import Monitor

class MonitorHTTPTests(unittest.TestCase):
 def setUp(self):
  self.f=fixtures.ReaderTests();self.f.setUp();self.f.player();self.s=Service([(self.f.world,self.f.profile)],self.f.output);self.key=next(iter(self.s.worlds));self.m=Monitor(self.s,[self.f.profile]);self.server=make_server(self.s,0);self.server.monitor=self.m;self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.origin='http://127.0.0.1:'+str(self.server.server_port)
 def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join();self.m.stop();self.f.tearDown()
 def call(self,method,path,body=None,auth=True):
  c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5);headers={'Origin':self.origin,'Content-Type':'application/json'}
  if auth:headers['X-Toolkit-Token']=self.s.token
  try:c.request(method,path,json.dumps(body) if body is not None else None,headers);r=c.getresponse();return r.status,json.loads(r.read())
  finally:c.close()
 def test_status_and_configuration(self):
  self.assertEqual(self.call('GET','/api/monitor')[0],200);code,value=self.call('POST','/api/monitor',{'session_seconds':4,'read_seconds':20,'manual':self.key});self.assertEqual(code,200);self.assertEqual(value['manual'],self.key);self.assertEqual(self.m.read_seconds,20)
 def test_auth_and_invalid_intervals(self):
  self.assertEqual(self.call('GET','/api/monitor',auth=False)[0],403);self.assertEqual(self.call('POST','/api/monitor',{'session_seconds':0,'read_seconds':60})[0],400);self.assertEqual(self.call('POST','/api/shutdown',{},auth=False)[0],403);self.assertTrue(self.thread.is_alive())
 def test_shutdown_stops_server_loop(self):
  self.assertEqual(self.call('POST','/api/shutdown',{})[0],200);self.thread.join(timeout=5);self.assertFalse(self.thread.is_alive())

if __name__=='__main__':unittest.main()
