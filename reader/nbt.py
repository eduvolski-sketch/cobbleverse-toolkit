"""Bounded, read-only Java NBT decoder (stdlib, Python 3.12)."""
import gzip
import io
import struct
import zlib

MAX_BYTES = 32 * 1024 * 1024
MAX_ITEMS = 500_000

class NBTError(ValueError):
    pass

def decode(data):
    if len(data) > MAX_BYTES:
        raise NBTError('Arquivo excede limite de 32 MiB')
    if data[:2] == b'\x1f\x8b':
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            data = stream.read(MAX_BYTES + 1)
    elif len(data)>2 and data[0] == 0x78:
        dec = zlib.decompressobj()
        try:data = dec.decompress(data, MAX_BYTES + 1)
        except zlib.error as exc:raise NBTError('Zlib inválido') from exc
        if not dec.eof:
            raise NBTError('Zlib incompleto ou descomprimido acima do limite')
    if len(data)>MAX_BYTES:
        raise NBTError('NBT descomprimido excede 32 MiB')
    stream = io.BytesIO(data)
    budget = [MAX_ITEMS]
    def take(n):
        if n<0 or n>MAX_BYTES: raise NBTError('Tamanho inválido')
        b=stream.read(n)
        if len(b)!=n: raise NBTError('NBT truncado')
        return b
    def number(fmt): return struct.unpack('>'+fmt,take(struct.calcsize('>'+fmt)))[0]
    def string():
        # Java modified UTF-8 uses C0 80 for NUL and surrogate pairs for astral chars.
        b=take(number('H')).replace(b'\xc0\x80',b'\x00')
        return b.decode('utf-8','surrogatepass').encode('utf-16','surrogatepass').decode('utf-16','replace')
    def count():
        n=number('i')
        if n<0 or n>MAX_ITEMS: raise NBTError('Contagem NBT inválida')
        return n
    def value(tag,depth=0):
        budget[0]-=1
        if depth>64 or budget[0]<0: raise NBTError('Complexidade NBT excedida')
        if tag in range(1,7): return number({1:'b',2:'h',3:'i',4:'q',5:'f',6:'d'}[tag])
        if tag==7:return list(take(count()))
        if tag==8:return string()
        if tag==9:
            child=number('B');n=count()
            if child==0 and n:raise NBTError('Lista TAG_End não vazia')
            return [value(child,depth+1) for _ in range(n)]
        if tag==10:
            result={}
            while True:
                child=number('B')
                if child==0:return result
                name=string()
                if name in result:raise NBTError('Chave duplicada NBT')
                result[name]=value(child,depth+1)
        if tag in (11,12):
            n=count();return [number('i' if tag==11 else 'q') for _ in range(n)]
        raise NBTError('TAG desconhecida: '+str(tag))
    tag=number('B')
    if tag!=10:raise NBTError('Raiz NBT deve ser compound')
    name=string();result=value(tag)
    if stream.read(1):raise NBTError('Bytes extras após raiz NBT')
    return result
