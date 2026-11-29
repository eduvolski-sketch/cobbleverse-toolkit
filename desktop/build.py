from pathlib import Path
import zipfile,shutil,subprocess,json,sys
src=Path(__file__).resolve().parents[1];deps=Path(sys.argv[1]).resolve();dist=Path(sys.argv[2]).resolve()
if dist==src or src in dist.parents:raise SystemExit('Destino deve ficar fora da fonte')
dist.mkdir(parents=True,exist_ok=True)
# Explicit runtime allowlist: never copy Git, tests, user data or dependencies.
if any(dist.iterdir()):raise SystemExit('Build destination must be empty')
(dist/'toolkit').mkdir()
for folder in ['js','css','reader','desktop']:
 shutil.copytree(src/folder,dist/'toolkit'/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc','test_*','*.ico','*.cs','*.manifest','build.py'))
for name in ['index.html','admin.html']:
 shutil.copy2(src/name,dist/'toolkit'/name)
(dist/'toolkit/assets').mkdir()
shutil.copy2(src/'assets/pokemon-placeholder.svg',dist/'toolkit/assets/pokemon-placeholder.svg')
for name in ['README.md','README.pt-BR.md','LICENSE','THIRD-PARTY-NOTICES.md','CHANGELOG.md','dependencies.json','INSTRUCOES-DESKTOP.md']:
 shutil.copy2(src/name,dist/name)
shutil.copytree(src/'licenses',dist/'licenses')
shutil.copytree(src/'docs',dist/'docs')
(dist/'source-tools').mkdir()
shutil.copy2(src/'tools/build_public_catalog.py',dist/'source-tools/build_public_catalog.py')
for mode in ['normal','shiny']:(dist/'assets/pokemon'/mode).mkdir(parents=True,exist_ok=True)
(dist/'runtime').mkdir(exist_ok=True)
with zipfile.ZipFile(deps/'python-3.12.10-embed-amd64.zip') as z:z.extractall(dist/'runtime')
for file in ['Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll','WebView2Loader.dll']:shutil.copy2(deps/file,dist/file)
csc='C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe'
args=[csc,'/nologo','/target:winexe','/platform:x64','/optimize+','/out:'+str(dist/'CobbleverseToolkit.exe'),'/win32icon:'+str(src/'desktop/toolkit.ico'),'/win32manifest:'+str(src/'desktop/app.manifest'),'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll','/reference:System.Net.Http.dll','/reference:System.Web.Extensions.dll','/reference:'+str(dist/'Microsoft.Web.WebView2.Core.dll'),'/reference:'+str(dist/'Microsoft.Web.WebView2.WinForms.dll'),str(src/'desktop/Program.cs')]
r=subprocess.run(args,capture_output=True,text=True);print(r.stdout,r.stderr);assert r.returncode==0
print('EXE', (dist/'CobbleverseToolkit.exe').stat().st_size)
