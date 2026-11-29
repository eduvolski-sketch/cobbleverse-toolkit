"""Read-only image allowlist. Matching species/forms belongs to the shared JS resolver."""
import hashlib,os,struct,threading
from pathlib import Path

FORMATS={'.png':'image/png','.webp':'image/webp','.jpg':'image/jpeg','.jpeg':'image/jpeg'}
LIMIT=20*1024*1024

def image_kind(path):
    if path.suffix.lower() not in FORMATS or not 0<path.stat().st_size<=LIMIT:raise ValueError('Formato ou tamanho não permitido (máximo 20 MiB).')
    with path.open('rb') as f:
        head=f.read(32);f.seek(-min(12,path.stat().st_size),2);tail=f.read()
    ext=path.suffix.lower()
    if ext=='.png':
        if len(head)<24 or not head.startswith(b'\x89PNG\r\n\x1a\n') or head[12:16]!=b'IHDR' or b'IEND' not in tail:raise ValueError('PNG inválido.')
        w,h=struct.unpack('>II',head[16:24])
        if not 0<w<=8192 or not 0<h<=8192 or w*h>32000000:raise ValueError('Dimensões PNG excedem o limite.')
    elif ext in ('.jpg','.jpeg'):
        if not head.startswith(b'\xff\xd8\xff') or not tail.endswith(b'\xff\xd9'):raise ValueError('JPEG inválido.')
    elif not (head[:4]==b'RIFF' and head[8:12]==b'WEBP' and head[12:16] in [b'VP8 ',b'VP8L',b'VP8X'] and int.from_bytes(head[4:8],'little')+8==path.stat().st_size):raise ValueError('WEBP inválido.')
    return FORMATS[ext]

class ImageLibrary:
    def __init__(self,root):self.root=Path(root).resolve();self.lock=threading.RLock();self.files={};self.report=None
    def safe(self,path):
        path=Path(path)
        try:
            # Reject links/junctions, including ancestors under the authorized root.
            relative=path.relative_to(self.root)
            current=self.root
            for part in relative.parts:
                current=current/part
                if current.is_symlink() or (hasattr(current,'is_junction') and current.is_junction()):return False
            return path.resolve().is_relative_to(self.root)
        except (OSError,ValueError):return False
    def scan(self):
        with self.lock:
            files={};entries=[];issues=[];count=0
            if not self.root.is_dir():issues.append({'file':'','reason':'Pasta indisponível ou inexistente.'})
            else:
                try:
                    for directory,dirs,names in os.walk(self.root,followlinks=False,onerror=lambda e:issues.append({'file':'','reason':'Uma pasta não pôde ser lida.'})):
                        dirs[:]=[d for d in dirs if Path(directory)==self.root and d.lower() in ('normal','shiny')]
                        for d in list(dirs):
                            if not self.safe(Path(directory)/d):
                                dirs.remove(d);issues.append({'file':(Path(directory)/d).relative_to(self.root).as_posix(),'reason':'Pasta vinculada ou caminho não autorizado.'})
                        for name in sorted(names):
                            p=Path(directory)/name;rel=p.relative_to(self.root).as_posix()
                            if name=='.gitkeep':continue
                            count+=1
                            if count>50000:issues.append({'file':'','reason':'Limite de 50000 arquivos; catálogo parcial.'});dirs[:]=[];break
                            try:
                                if not self.safe(p):raise ValueError('Link externo ou caminho não autorizado.')
                                parts=rel.split('/')
                                if len(parts)!=2 or parts[0].lower() not in ('normal','shiny'):raise ValueError('Use normal/ ou shiny/, sem subpastas adicionais.')
                                kind=image_kind(p)
                                stat=p.stat();key=hashlib.sha256((rel+'|'+str(stat.st_size)+'|'+str(stat.st_mtime_ns)).encode()).hexdigest()[:32]
                                files[key]=(p,kind);entries.append({'id':key,'file':rel,'stem':p.stem,'shiny':parts[0].lower()=='shiny'})
                            except (OSError,ValueError) as e:issues.append({'file':rel,'reason':str(e) if isinstance(e,ValueError) else 'Arquivo indisponível.'})
                        if count>50000:break
                except OSError:issues.append({'file':'','reason':'Pasta temporariamente indisponível.'})
            self.files=files;self.report={'directory':str(self.root),'found':count,'entries':entries,'issues':issues};return self.report
    def get(self,key):
        with self.lock:
            if key not in self.files:raise ValueError('Imagem fora do catálogo autorizado.')
            path,kind=self.files[key]
            if not self.safe(path) or image_kind(path)!=kind:raise ValueError('Imagem indisponível ou alterada.')
            return path.read_bytes(),kind
