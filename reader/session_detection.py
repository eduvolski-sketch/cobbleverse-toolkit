"""Windows observations only. Never opens game files for write or acquires their locks."""
import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path
import re


def command_profile(command):
    """Do not retain or expose command lines: launcher arguments can contain tokens."""
    if not any(marker in command.lower() for marker in ['net.fabricmc.loader', 'net.minecraft.client.main.main', 'net.minecraft.launchwrapper']):
        return None
    match=re.search(r'(?:^|\s)--gameDir(?:=|\s+)(?:"([^"]+)"|(\S+))',command,re.I)
    return Path(match.group(1) or match.group(2)).resolve() if match else None


def windows_processes():
    if os.name!='nt':return {'known':False,'profiles':{},'reason':'Detecção nativa disponível somente no Windows.'}
    class ENTRY(C.Structure):
        _fields_=[('size',W.DWORD),('usage',W.DWORD),('pid',W.DWORD),('heap',C.c_size_t),('module',W.DWORD),('threads',W.DWORD),('parent',W.DWORD),('priority',W.LONG),('flags',W.DWORD),('exe',W.WCHAR*260)]
    class STRING(C.Structure):
        _fields_=[('length',W.USHORT),('maximum',W.USHORT),('buffer',C.c_void_p)]
    kernel=C.WinDLL('kernel32',use_last_error=True);nt=C.WinDLL('ntdll')
    kernel.CreateToolhelp32Snapshot.argtypes=[W.DWORD,W.DWORD];kernel.CreateToolhelp32Snapshot.restype=W.HANDLE
    kernel.Process32FirstW.argtypes=[W.HANDLE,C.POINTER(ENTRY)];kernel.Process32NextW.argtypes=[W.HANDLE,C.POINTER(ENTRY)]
    kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];kernel.OpenProcess.restype=W.HANDLE
    kernel.CloseHandle.argtypes=[W.HANDLE]
    nt.NtQueryInformationProcess.argtypes=[W.HANDLE,W.ULONG,C.c_void_p,W.ULONG,C.POINTER(W.ULONG)];nt.NtQueryInformationProcess.restype=W.LONG
    snapshot=kernel.CreateToolhelp32Snapshot(2,0)
    if snapshot==C.c_void_p(-1).value:raise OSError('Inventário de processos indisponível')
    profiles={};unknown=False;java_count=0;entry=ENTRY();entry.size=C.sizeof(entry)
    try:
        ok=kernel.Process32FirstW(snapshot,C.byref(entry))
        while ok:
            if entry.exe.lower() in ['java.exe','javaw.exe']:
                java_count+=1
                handle=kernel.OpenProcess(0x1000,False,entry.pid)
                if not handle:unknown=True
                else:
                    try:
                        length=W.ULONG();nt.NtQueryInformationProcess(handle,60,None,0,C.byref(length))
                        if not C.sizeof(STRING)<=length.value<=131072:unknown=True
                        else:
                            buffer=C.create_string_buffer(length.value)
                            code=nt.NtQueryInformationProcess(handle,60,buffer,length.value,C.byref(length))
                            if code<0:unknown=True
                            else:
                                string=STRING.from_buffer(buffer);start=C.addressof(buffer)
                                if string.length%2 or not string.buffer or not start<=string.buffer<=start+C.sizeof(buffer)-string.length:unknown=True
                                else:
                                    command=C.wstring_at(string.buffer,string.length//2);profile=command_profile(command)
                                    if not profile and ('--gamedir' in command.lower() or 'net.fabricmc.loader' in command.lower()):unknown=True
                                    del command
                                    if profile:profiles.setdefault(str(profile),[]).append(entry.pid)
                    finally:kernel.CloseHandle(handle)
            ok=kernel.Process32NextW(snapshot,C.byref(entry))
    finally:kernel.CloseHandle(snapshot)
    return {'known':not unknown,'profiles':profiles,'java_count':java_count,'reason':'Um processo Java não pôde ser identificado.' if unknown else None}


def lock_state(path):
    """Read a byte, never acquire a lock. Windows error 33 means an exclusive byte-range lock."""
    if os.name!='nt':return 'unknown'
    kernel=C.WinDLL('kernel32',use_last_error=True)
    kernel.CreateFileW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE];kernel.CreateFileW.restype=W.HANDLE
    kernel.ReadFile.argtypes=[W.HANDLE,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p];kernel.CloseHandle.argtypes=[W.HANDLE]
    # Share read/write/delete, OPEN_EXISTING: do not deny the game's own access.
    handle=kernel.CreateFileW(str(path),0x80000000,7,None,3,0,None)
    if handle==C.c_void_p(-1).value:return 'missing' if C.get_last_error() in [2,3] else 'unknown'
    try:
        byte=C.create_string_buffer(1);count=W.DWORD()
        if kernel.ReadFile(handle,byte,1,C.byref(count),None):return 'free'
        return 'locked' if C.get_last_error()==33 else 'unknown'
    finally:kernel.CloseHandle(handle)


def log_hint(profile):
    """Bounded diagnostic only. A stale log never activates or closes a session."""
    try:
        p=Path(profile)/'logs/latest.log'
        with p.open('rb') as stream:
            stream.seek(max(0,p.stat().st_size-65536));text=stream.read(65536).decode('utf-8',errors='replace')
        start=text.rfind('Starting integrated minecraft server');stop=max(text.rfind('Stopping server'),text.rfind('Stopping!'))
        return 'integrated_start_seen' if start>stop else 'stop_seen' if stop>=0 else 'no_session_marker'
    except OSError:return 'unavailable'


class Detector:
    def __init__(self,profiles,process_probe=windows_processes,lock_probe=lock_state):
        self.profiles=[Path(p).resolve() for p in profiles];self.process_probe=process_probe;self.lock_probe=lock_probe
    def observe(self,worlds,manual=None):
        try:processes=self.process_probe()
        except (OSError,ValueError,AttributeError):processes={'known':False,'profiles':{},'reason':'Processos indisponíveis. Use seleção manual.'}
        running={str(Path(p).resolve()):ids for p,ids in processes['profiles'].items() if Path(p).resolve() in self.profiles}
        if not running:
            if (not processes['known'] or processes.get('java_count',0)>0) and manual in worlds and self.lock_probe(worlds[manual]['path']/'session.lock')=='locked':
                return {'state':'active','world':manual,'conclusive':True,'manual':True,'session':['manual-locked'],'reason':'Seleção manual confirmada por bloqueio; processo não pôde ser associado ao perfil.'}
            if manual in worlds and processes.get('java_count',0)>0 and self.lock_probe(worlds[manual]['path']/'session.lock') in ['free','missing']:
                return {'state':'waiting','world':None,'conclusive':True,'reason':'Mundo selecionado sem bloqueio ativo.'}
            return {'state':'closed' if processes['known'] else 'identifying','world':None,'conclusive':processes['known'],'reason':processes.get('reason')}
        candidates=[];ambiguous=False;eligible=[]
        for key,w in list(worlds.items()):
            if str(w['profile']) not in running:continue
            eligible.append(key);state=self.lock_probe(w['path']/'session.lock')
            if state=='locked':candidates.append(key)
            if state=='unknown':ambiguous=True
        # A manual choice resolves multiple/unknown locks, never overrides a known free/missing lock.
        if manual in eligible and self.lock_probe(worlds[manual]['path']/'session.lock') in ['locked','unknown']:
            key=manual;return {'state':'active','world':key,'conclusive':True,'manual':True,'session':running[str(worlds[key]['profile'])],'log_hint':log_hint(worlds[key]['profile'])}
        if len(candidates)==1 and not ambiguous:
            key=candidates[0];return {'state':'active','world':key,'conclusive':True,'manual':False,'session':running[str(worlds[key]['profile'])],'log_hint':log_hint(worlds[key]['profile'])}
        return {'state':'identifying' if candidates or ambiguous or len(running)>1 else 'waiting','world':None,'conclusive':not(candidates or ambiguous or len(running)>1),'reason':'Mundo ambíguo; selecione manualmente.' if candidates or ambiguous else None}
