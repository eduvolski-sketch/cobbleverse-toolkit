"""Desktop adapter. Reuses the V1.6A server; exits if its owning window process disappears."""
import argparse,ctypes as C,os,sys,threading,socket
from ctypes import wintypes as W
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reader'))
import reader

def parent_handle(pid,creation):
    kernel=C.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];kernel.OpenProcess.restype=W.HANDLE
    kernel.GetProcessTimes.argtypes=[W.HANDLE,*([C.POINTER(W.FILETIME)]*4)]
    kernel.CloseHandle.argtypes=[W.HANDLE]
    handle=kernel.OpenProcess(0x1000|0x100000,False,pid)
    if not handle:raise ValueError('Janela proprietária indisponível')
    start,end,kernel_time,user_time=[W.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(handle,C.byref(start),C.byref(end),C.byref(kernel_time),C.byref(user_time)) or ((start.dwHighDateTime<<32)|start.dwLowDateTime)!=creation:
        kernel.CloseHandle(handle);raise ValueError('Identidade da janela proprietária inválida')
    return kernel,handle

def validate_app_root(root,profile=None):
    root=Path(root).resolve();app=Path(__file__).resolve().parents[1]
    profiles=list((Path(os.getenv('APPDATA',''))/'ModrinthApp/profiles').glob('*'))
    if profile:profiles.append(Path(profile).resolve())
    if reader.inside(root,app) or any(p.is_dir() and reader.inside(root,p) for p in profiles):
        raise ValueError('Dados do aplicativo devem ficar fora do Toolkit e dos perfis Minecraft')
    return root

def main():
    parser=argparse.ArgumentParser(add_help=False);parser.add_argument('--owner-pid',type=int,required=True);parser.add_argument('--owner-start',type=int,required=True);parser.add_argument('--app-root',required=True)
    own,args=parser.parse_known_args();profile=Path(args[args.index('--profile')+1]) if '--profile' in args else None
    validate_app_root(own.app_root,profile)
    kernel,handle=parent_handle(own.owner_pid,own.owner_start)
    kernel.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD];kernel.WaitForSingleObject.restype=W.DWORD
    stop=threading.Event()
    def watch():
        while not stop.is_set():
            result=kernel.WaitForSingleObject(handle,500)
            if result==0:os._exit(0)
            if result==0xffffffff:os._exit(1)
    watcher=threading.Thread(target=watch,name='desktop-owner-watch',daemon=True);watcher.start()
    import server
    class ExclusiveLoopbackServer(server.ThreadingHTTPServer):
        allow_reuse_address=False
        def server_bind(self):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            super().server_bind()
    server.ThreadingHTTPServer=ExclusiveLoopbackServer
    sys.argv=[sys.argv[0]]+args
    try:server.main()
    finally:stop.set();watcher.join(timeout=2);kernel.CloseHandle(handle)

if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as e:raise SystemExit('Inicialização desktop interrompida: '+str(e))
