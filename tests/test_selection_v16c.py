import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reader'))
import test_reader as fixtures
from server import Service
from session_monitor import Monitor
class SelectionTests(unittest.TestCase):
 def setUp(self):
  self.fixture=fixtures.ReaderTests();self.fixture.setUp();self.fixture.player();self.service=Service([(self.fixture.world,self.fixture.profile)],self.fixture.output);self.key=next(iter(self.service.worlds))
 def tearDown(self):self.fixture.tearDown()
 def test_selection_survives_service_restart(self):
  self.service.select_world(self.key);other=Service([(self.fixture.world,self.fixture.profile)],self.fixture.output);self.assertEqual(other.settings()['selected_world'],self.key)
 def test_monitor_settings_preserve_selection(self):
  self.service.select_world(self.key);Monitor(self.service,[self.fixture.profile]).configure(12,75,None);self.assertEqual(self.service.settings()['selected_world'],self.key);self.assertEqual(self.service.settings()['read_seconds'],75)
 def test_selection_preserves_existing_configuration(self):
  self.service.update_settings({'profiles':['custom-profile'],'read_seconds':45});self.service.select_world(self.key);self.assertEqual(self.service.settings()['profiles'],['custom-profile']);self.assertEqual(self.service.settings()['read_seconds'],45)
 def test_invalid_selection_never_overwrites(self):
  self.service.select_world(self.key)
  with self.assertRaises(ValueError):self.service.select_world('unknown')
  self.assertEqual(self.service.settings()['selected_world'],self.key)
 def test_removed_selection_retained_for_warning(self):
  self.service.select_world(self.key);other=Service([],self.fixture.output);self.assertEqual(other.settings()['selected_world'],self.key);self.assertFalse(other.worlds)
if __name__=='__main__':unittest.main()
