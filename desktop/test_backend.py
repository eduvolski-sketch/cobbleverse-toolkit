import ctypes as C,os,tempfile,unittest
from ctypes import wintypes as W
from pathlib import Path
import backend

class DesktopBackendTests(unittest.TestCase):
 def test_rejects_data_inside_toolkit(self):
  with self.assertRaises(ValueError):backend.validate_app_root(Path(__file__).resolve().parents[1]/'data')
 def test_rejects_data_inside_minecraft_profile_without_writes(self):
  with tempfile.TemporaryDirectory() as root:
   profile=Path(root)/'profile';profile.mkdir()
   with self.assertRaises(ValueError):backend.validate_app_root(profile/'desktop-data',profile)
   self.assertEqual(list(profile.iterdir()),[])
 def test_accepts_external_data_directory_without_creating_it(self):
  with tempfile.TemporaryDirectory() as root:
   profile=Path(root)/'profile';profile.mkdir();external=Path(root)/'desktop-data';self.assertEqual(backend.validate_app_root(external,profile),external.resolve());self.assertFalse(external.exists())
 def test_missing_owner_is_rejected(self):
  with self.assertRaises(ValueError):backend.parent_handle(0,0)
 def test_wrong_owner_creation_time_is_rejected(self):
  with self.assertRaises(ValueError):backend.parent_handle(os.getpid(),0)
 def test_current_owner_handle_is_valid(self):
  kernel=C.WinDLL('kernel32');kernel.GetCurrentProcess.restype=W.HANDLE;kernel.GetProcessTimes.argtypes=[W.HANDLE,*([C.POINTER(W.FILETIME)]*4)];times=[W.FILETIME() for _ in range(4)];self.assertTrue(kernel.GetProcessTimes(kernel.GetCurrentProcess(),*[C.byref(t) for t in times]));creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime;api,handle=backend.parent_handle(os.getpid(),creation);self.assertTrue(handle);api.CloseHandle(handle)

if __name__=='__main__':unittest.main()
