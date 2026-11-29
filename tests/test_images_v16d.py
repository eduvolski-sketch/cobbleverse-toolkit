import sys,tempfile,unittest,zlib,struct,json,threading,urllib.request,urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reader'))
from images import ImageLibrary
from server import Service,make_server

def png():
 def chunk(k,b):return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0\0\0\0'))+chunk(b'IEND',b'')
class ImagesTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'images';(self.root/'normal').mkdir(parents=True);(self.root/'shiny').mkdir();self.library=ImageLibrary(self.root)
 def tearDown(self):self.tmp.cleanup()
 def add(self,name='normal/pikachu.png',data=None):p=self.root/name;p.write_bytes(png() if data is None else data);return p
 def test_scan_and_read_valid_png(self):
  self.add();r=self.library.scan();self.assertEqual(len(r['entries']),1);self.assertEqual(self.library.get(r['entries'][0]['id'])[0],png())
 def test_invalid_and_unsupported_files(self):
  self.add('normal/pikachu.png',b'not an image');self.add('normal/pikachu.svg',b'<svg/>');r=self.library.scan();self.assertEqual(len(r['issues']),2);self.assertFalse(r['entries'])
 def test_case_insensitive_folder_and_extension(self):
  (self.root/'NORMAL').mkdir(exist_ok=True);self.add('NORMAL/0025.PNG');self.assertEqual(len(self.library.scan()['entries']),1)
 def test_refresh_finds_new_files(self):
  self.assertFalse(self.library.scan()['entries']);self.add();self.assertEqual(len(self.library.scan()['entries']),1)
 def test_stale_removed_image_fails_without_arbitrary_access(self):
  p=self.add();key=self.library.scan()['entries'][0]['id'];p.unlink()
  with self.assertRaises((OSError,ValueError)):self.library.get(key)
  with self.assertRaises(ValueError):self.library.get('../secret')
 def test_default_root_survives_service_restart(self):
  s=Service([],Path(self.tmp.name)/'state',self.root);again=Service([],s.state,self.root);self.assertEqual(again.images.root,self.root)
 def test_source_bytes_and_mtime_unchanged(self):
  p=self.add();before=(p.read_bytes(),p.stat().st_mtime_ns);key=self.library.scan()['entries'][0]['id'];self.library.get(key);self.assertEqual(before,(p.read_bytes(),p.stat().st_mtime_ns))
 def test_external_file_is_never_served_even_if_injected_in_map(self):
  outside=Path(self.tmp.name)/'outside.png';outside.write_bytes(png());self.library.files['bad']=(outside,'image/png')
  with self.assertRaises(ValueError):self.library.get('bad')
 def test_files_outside_variant_folders_are_diagnosed(self):
  self.add('pikachu.png');r=self.library.scan();self.assertFalse(r['entries']);self.assertEqual(len(r['issues']),1)
 def test_http_requires_session_and_restricts_file_ids(self):
  self.add();s=Service([],Path(self.tmp.name)/'state',self.root);server=make_server(s,0);threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port)
  try:
   request=urllib.request.Request(base+'/api/images',headers={'X-Toolkit-Token':s.token});r=json.load(urllib.request.urlopen(request));url=base+'/images/'+r['entries'][0]['id']
   with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(url)
   self.assertEqual(urllib.request.urlopen(url+'?token='+s.token).read(),png())
   with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(base+'/images/not-authorized?token='+s.token)
  finally:server.shutdown();server.server_close()
if __name__=='__main__':unittest.main()
