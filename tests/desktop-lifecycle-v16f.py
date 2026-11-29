import ctypes as C,json,os,socket,subprocess,sys,tempfile,time,shutil
from ctypes import wintypes as W
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reader'))
import test_reader as fixture_module
from audit_real import hashes
from reader import world_identity
APP=Path(__file__).resolve().parents[1]
EXE=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else APP.parent/'dist/Cobbleverse-Toolkit-V1.6F/CobbleverseToolkit.exe'
k=C.WinDLL('kernel32',use_last_error=True);u=C.WinDLL('user32',use_last_error=True)
k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE;k.CloseHandle.argtypes=[W.HANDLE]
k.GetProcessTimes.argtypes=[W.HANDLE,*([C.POINTER(W.FILETIME)]*4)]
class MEMORY(C.Structure):
 _fields_=[('cb',W.DWORD),('faults',W.DWORD)]+[(name,C.c_size_t) for name in ['peak_working','working','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile','private']]
getmemory=C.WinDLL('psapi').GetProcessMemoryInfo;getmemory.argtypes=[W.HANDLE,C.POINTER(MEMORY),W.DWORD]
def sample(pid):
 h=k.OpenProcess(0x1000,False,pid)
 if not h:return None
 try:
  times=[W.FILETIME() for _ in range(4)]
  if not k.GetProcessTimes(h,*[C.byref(v) for v in times]):return None
  def val(t):return (t.dwHighDateTime<<32)|t.dwLowDateTime
  if val(times[1])!=0:return None
  mem=MEMORY();mem.cb=C.sizeof(mem);assert getmemory(h,C.byref(mem),mem.cb)
  return {'start':val(times[0]),'cpu':(val(times[2])+val(times[3]))/1e7,'working':mem.working,'private':mem.private}
 finally:k.CloseHandle(h)
def window(pid):
 found=[];callback=C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
 u.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)];u.GetWindowTextW.argtypes=[W.HWND,W.LPWSTR,C.c_int]
 @callback
 def visit(hwnd,param):
  p=W.DWORD();u.GetWindowThreadProcessId(hwnd,C.byref(p))
  if p.value==pid:
   text=C.create_unicode_buffer(256);u.GetWindowTextW(hwnd,text,256)
   if 'Cobbleverse Toolkit' in text.value:found.append((hwnd,text.value))
  return True
 u.EnumWindows(visit,0);return found[0] if found else None
u.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
fixture=fixture_module.ReaderTests();fixture.setUp();fixture.player();data=fixture.base/'desktop-data';profile=fixture.profile
shutil.copytree(fixture.world,fixture.world.parent/'segundo-mundo')
before=hashes(profile)
with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
owned=[];checks=[];metrics={};all_seen={}
def launch(mode,hold=1500):
 result=fixture.base/(mode+'.json');result.unlink(missing_ok=True);args=[str(EXE),'--test-root',str(data),'--test-profile',str(profile),'--test-port',str(port),'--smoke-result',str(result),'--smoke-mode',mode,'--smoke-hold-ms',str(hold),'--smoke-world',str(fixture.world)]
 p=subprocess.Popen(args);owned.append(p);return p,result,args
def evidence(path,p,field='ready'):
 for _ in range(600):
  try:
   value=json.loads(path.read_text());
   if value.get('error'):raise AssertionError(value['error'])
   if value.get(field):return value
  except (FileNotFoundError,json.JSONDecodeError):pass
  if p.poll() is not None:raise AssertionError('Executable exited before '+field)
  time.sleep(.1)
 raise TimeoutError(field)
def remember(p,d):
 for pid in [p.pid]+d.get('backend_pids',[])+d.get('webview_pids',[]):
  value=sample(pid)
  if value:all_seen[pid]=value['start']
def no_orphans():
 for _ in range(100):
  live=[pid for pid,start in all_seen.items() if (value:=sample(pid)) and value['start']==start]
  if not live:return
  time.sleep(.1)
 raise AssertionError('Owned processes remain: '+str(live))
try:
 first,result,args=launch('first',4000);d=evidence(result,first);assert window(first.pid);remember(first,d);checks.append('EXE opens a dedicated named native window and bundled Python service')
 duplicate=subprocess.Popen(args);owned.append(duplicate);duplicate.wait(timeout=5);assert duplicate.returncode==2;checks.append('duplicate exits with code 2; existing window retained')
 d=evidence(result,first,'smoke_done');remember(first,d);assert d['main_list_selection_preserved']=='true';assert d['admin_loaded']=='true' and d['png_exported'] and d['manual_world_restart'];first.wait(timeout=25)
 assert json.loads((data/'data/monitor-config.json').read_text())['selected_world']==world_identity(fixture.world.parent/'segundo-mundo');d=json.loads(result.read_text());assert d['maximized_no_horizontal_overflow']=='true' and d['reduced_no_horizontal_overflow']=='true';assert d['closed_cleanly'] and d['backend_stopped'] and d['owned_webview_processes_remaining']==0;no_orphans();checks.append('graceful close; no owned processes remain')
 (APP/'tests/v16f-native-maximized.png').write_bytes((data/'desktop-maximized.png').read_bytes());(APP/'tests/v16f-native-reduced.png').write_bytes((data/'desktop-reduced.png').read_bytes());png=data/'test-chart.png';assert png.read_bytes().startswith(b'\x89PNG\r\n\x1a\n');(APP/'tests/v16f-chart-synthetic.png').write_bytes(png.read_bytes());(APP/'tests/v16f-preview-synthetic.png').write_bytes((data/'desktop-preview.png').read_bytes());checks.append('PNG export in WebView2 and manual-world restart path')
 again,result,args=launch('reopen');d=evidence(result,again,'smoke_done');remember(again,d);assert d['main_list_selection_preserved']=='true';assert d['localStorage_preserved']=='true' and d['favorite_preserved']=='true' and d['session_seconds']==7 and d['read_seconds']==45;again.wait(timeout=25);no_orphans();checks.append('reopen preserves browser data, favorites, selected world and monitor intervals')
 observed,result,args=launch('observe');d=evidence(result,observed);remember(observed,d);time.sleep(2);d=json.loads(result.read_text());ids=[observed.pid]+d.get('backend_pids',[])+d.get('webview_pids',[])
 initial={pid:sample(pid) for pid in ids};start=time.perf_counter();peak_working=peak_private=0
 for _ in range(12):
  time.sleep(1);samples=[sample(pid) for pid in ids];samples=[v for v in samples if v];peak_working=max(peak_working,sum(v['working'] for v in samples));peak_private=max(peak_private,sum(v['private'] for v in samples))
 elapsed=time.perf_counter()-start;cpu=0
 for pid,old in initial.items():
  new=sample(pid)
  if new and old and new['start']==old['start']:cpu+=new['cpu']-old['cpu']
 metrics={'seconds':round(elapsed,3),'processes_sampled':len(ids),'cpu_seconds':round(cpu,6),'cpu_percent_of_one_core':round(cpu/elapsed*100,4),'peak_sum_working_set_bytes':peak_working,'peak_sum_private_bytes':peak_private,'scenario':'desktop admin open; one synthetic player; Minecraft closed; shared pages may be counted more than once in working set'}
 hwnd,title=window(observed.pid);assert u.PostMessageW(hwnd,0x10,0,0);observed.wait(timeout=25);no_orphans();checks.append('native window close message stops service and WebView processes')
 crash,result,args=launch('observe');d=evidence(result,crash);time.sleep(1);d=json.loads(result.read_text());remember(crash,d);crash.kill();crash.wait(timeout=5);no_orphans();checks.append('abrupt owner termination also leaves no tracked backend/WebView process')
 assert before==hashes(profile);checks.append('synthetic profile files byte/hash/mtime unchanged')
 report={'date':'2026-11-29','executable_bytes':EXE.stat().st_size,'checks':checks,'passed':True,'metrics':metrics,'maximized_and_reduced_no_horizontal_overflow':True,'main_list_selection_restored_after_exe_reopen':True,'real_minecraft':'not run','multiplayer_real':'not validated','default_appdata_tested':'isolated app-data root used to preserve user settings'}
 (APP/'tests/desktop-v1.6F-results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
finally:
 for p in owned:
  if p.poll() is None:p.kill();p.wait(timeout=5)
 time.sleep(.5)
 fixture.tearDown()
