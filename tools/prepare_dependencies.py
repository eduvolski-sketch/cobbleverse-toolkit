"""Download pinned build dependencies; not used by the running application."""
from pathlib import Path
import sys,json,hashlib,urllib.request,zipfile,shutil
root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]).resolve();dest.mkdir(parents=True,exist_ok=True)
for item in json.loads((root/'dependencies.json').read_text()):
 target=dest/item['file']
 if not target.exists():
  with urllib.request.urlopen(item['url'],timeout=90) as response: data=response.read()
  if hashlib.sha256(data).hexdigest()!=item['sha256']:raise SystemExit('Download checksum mismatch')
  target.write_bytes(data)
 if hashlib.sha256(target.read_bytes()).hexdigest()!=item['sha256']:raise SystemExit('Dependency checksum mismatch: '+target.name)
 if target.suffix=='.nupkg':
  with zipfile.ZipFile(target) as archive:
   mapping={'lib/net462/Microsoft.Web.WebView2.Core.dll':'Microsoft.Web.WebView2.Core.dll','lib/net462/Microsoft.Web.WebView2.WinForms.dll':'Microsoft.Web.WebView2.WinForms.dll','build/native/x64/WebView2Loader.dll':'WebView2Loader.dll'}
   for member,name in mapping.items():(dest/name).write_bytes(archive.read(member))
print('Verified build dependencies ready')
