using System;
using System.IO;
using System.Text;
using System.Drawing;
using System.Diagnostics;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Net.Http;
using System.Runtime.InteropServices;
using System.Security.Principal;
using System.Web.Script.Serialization;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Reflection;
[assembly: AssemblyTitle("Cobbleverse Toolkit")]
[assembly: AssemblyProduct("Cobbleverse Toolkit")]
[assembly: AssemblyVersion("1.6.6.0")]
[assembly: AssemblyFileVersion("1.6.6.0")]
[assembly: AssemblyInformationalVersion("V1.6F")]

static class Program {
    internal static string Root=AppDomain.CurrentDomain.BaseDirectory;
    internal static Dictionary<string,string> Args=new Dictionary<string,string>();
    internal static JavaScriptSerializer Json=new JavaScriptSerializer();
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hwnd);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr hwnd,int cmd);
    [STAThread] static int Main(string[] args) {
        for(int i=0;i<args.Length;i++) if(args[i].StartsWith("--") && i+1<args.Length) Args[args[i++]]=args[i];
        bool created;
        using(var mutex=new Mutex(true,"Local\\CobbleverseToolkit-"+WindowsIdentity.GetCurrent().User.Value,out created)) {
            if(!created) {
                foreach(var p in Process.GetProcessesByName("CobbleverseToolkit")) try {if(p.Id!=Process.GetCurrentProcess().Id && p.MainWindowHandle!=IntPtr.Zero){ShowWindow(p.MainWindowHandle,9);SetForegroundWindow(p.MainWindowHandle);break;}}catch{}
                return 2;
            }
            try {Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);Application.Run(new DesktopWindow());return 0;}
            catch(Exception e){MessageBox.Show("Não foi possível abrir o Toolkit.\n"+e.Message,"Cobbleverse Toolkit",MessageBoxButtons.OK,MessageBoxIcon.Error);return 1;}
            finally {mutex.ReleaseMutex();}
        }
    }
    internal static string Get(string key,string fallback){string value;return Args.TryGetValue(key,out value)?value:fallback;}
}

sealed class OwnedJob:IDisposable {
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode)] static extern IntPtr CreateJobObject(IntPtr attributes,string name);
    [DllImport("kernel32.dll")] static extern bool SetInformationJobObject(IntPtr job,int type,IntPtr info,uint length);
    [DllImport("kernel32.dll")] static extern bool IsProcessInJob(IntPtr process,IntPtr job,out bool result);
    [DllImport("kernel32.dll")] static extern bool AssignProcessToJobObject(IntPtr job,IntPtr process);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
    [StructLayout(LayoutKind.Sequential)] struct BASIC {public long PerProcess,PerJob;public uint Flags;public UIntPtr Min,Max;public uint Count;public UIntPtr Affinity;public uint Priority,Scheduling;}
    [StructLayout(LayoutKind.Sequential)] struct IO {public ulong Read,Write,Other,ReadBytes,WriteBytes,OtherBytes;}
    [StructLayout(LayoutKind.Sequential)] struct EXTENDED {public BASIC Basic;public IO IO;public UIntPtr ProcessMemory,JobMemory,PeakProcess,PeakJob;}
    IntPtr handle;
    internal OwnedJob(){handle=CreateJobObject(IntPtr.Zero,null);if(handle==IntPtr.Zero)throw new Exception("Não foi possível criar o controle de processos.");var info=new EXTENDED();info.Basic.Flags=0x2000;int size=Marshal.SizeOf(info);IntPtr memory=Marshal.AllocHGlobal(size);try{Marshal.StructureToPtr(info,memory,false);if(!SetInformationJobObject(handle,9,memory,(uint)size))throw new Exception("Não foi possível proteger o encerramento dos processos.");}finally{Marshal.FreeHGlobal(memory);}}
    internal bool Add(Process p){try{bool inside;if(IsProcessInJob(p.Handle,handle,out inside)&&inside)return true;return AssignProcessToJobObject(handle,p.Handle);}catch{return false;}}
    public void Dispose(){if(handle!=IntPtr.Zero){CloseHandle(handle);handle=IntPtr.Zero;}}
}

sealed class DesktopWindow:Form {
    readonly string appRoot,stateFile,port;
    string stateDir,world,profile,url,token;
    readonly HttpClient http;
    readonly OwnedJob job=new OwnedJob();
    Process backend;
    readonly List<int> backendPids=new List<int>();
    WebView2 view;
    CoreWebView2Environment environment;
    Label status;
    MenuStrip menu;
    bool busy=true,closing=false,closeRequested=false,closed=false;
    readonly Dictionary<int,long> webProcesses=new Dictionary<int,long>();
    readonly Dictionary<string,object> evidence=new Dictionary<string,object>();
    internal DesktopWindow(){
        Text="Cobbleverse Toolkit — V1.6F";Width=1280;Height=900;MinimumSize=new Size(800,600);StartPosition=FormStartPosition.CenterScreen;BackColor=Color.FromArgb(11,16,15);Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        appRoot=Path.GetFullPath(Program.Get("--test-root",Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"CobbleverseToolkit")));
        stateFile=Path.Combine(appRoot,"desktop-settings.json");port=Program.Get("--test-port","8765");stateDir=Path.Combine(appRoot,"data");world="";profile=Program.Get("--test-profile","");
        try{if(File.Exists(stateFile)){var d=Program.Json.Deserialize<Dictionary<string,string>>(File.ReadAllText(stateFile));if(d.ContainsKey("stateDirectory"))stateDir=d["stateDirectory"];if(d.ContainsKey("world"))world=d["world"];}}
        catch{ /* Keep an unreadable preference file intact; use defaults. */ }
        menu=new MenuStrip();menu.BackColor=Color.FromArgb(25,39,31);menu.ForeColor=Color.FromArgb(167,237,114);
        AddMenu("Administração",()=>Navigate("admin.html"));AddMenu("Ferramentas",()=>Navigate("index.html"));AddMenu("Selecionar mundo…",async()=>await ChooseWorld());AddMenu("Usar histórico existente…",async()=>await ChooseHistory());AddMenu("Sair",()=>Close());menu.Visible=false;
        status=new Label{Dock=DockStyle.Fill,Text="Iniciando o serviço local…",ForeColor=Color.White,TextAlign=ContentAlignment.MiddleCenter};Controls.Add(status);status.BringToFront();menu.BringToFront();
        http=new HttpClient(new HttpClientHandler{UseProxy=false});http.Timeout=TimeSpan.FromSeconds(3);
        Shown+=async(s,e)=>{try{await StartBackend();await StartView();SaveSettings();evidence["ready"]=true;WriteEvidence();if(Program.Args.ContainsKey("--smoke-result")&&Program.Get("--smoke-mode","")!="observe")await Smoke();}catch(Exception ex){evidence["error"]=ex.Message;WriteEvidence();status.Text="Não foi possível iniciar.\n"+ex.Message;status.Visible=true;if(!Program.Args.ContainsKey("--smoke-result"))MessageBox.Show(this,status.Text,"Cobbleverse Toolkit",MessageBoxButtons.OK,MessageBoxIcon.Error);closeRequested=true;}finally{busy=false;menu.Enabled=true;if(closeRequested)Close();}};
        FormClosing+=async(s,e)=>{if(closed)return;e.Cancel=true;closeRequested=true;if(busy||closing)return;closing=true;menu.Enabled=false;Text="Cobbleverse Toolkit — encerrando…";await StopAll();closed=true;Close();};
    }
    void AddMenu(string text,Action action){var item=new ToolStripMenuItem(text);item.Click+=(s,e)=>{if(!busy&&!closing)action();};menu.Items.Add(item);}
    static string Quote(string s){var b=new StringBuilder("\"");int slash=0;foreach(char c in s){if(c=='\\'){slash++;continue;}if(c=='"'){b.Append('\\',slash*2+1);b.Append(c);}else{b.Append('\\',slash);b.Append(c);}slash=0;}b.Append('\\',slash*2);b.Append('"');return b.ToString();}
    async Task StartBackend(){
        string executable=Path.Combine(Program.Root,"runtime","python.exe"),script=Path.Combine(Program.Root,"toolkit","desktop","backend.py");
        if(!File.Exists(executable)||!File.Exists(script))throw new Exception("Extraia a pasta completa do ZIP; não mova somente o executável.");
        string selectedProfile=profile;
        if(!String.IsNullOrEmpty(world)){var parent=Directory.GetParent(world);selectedProfile=parent.Name.Equals("saves",StringComparison.OrdinalIgnoreCase)?parent.Parent.FullName:parent.FullName;}
        var own=Process.GetCurrentProcess();string args="-I -B -u "+Quote(script)+" --owner-pid "+own.Id+" --owner-start "+own.StartTime.ToUniversalTime().ToFileTimeUtc()+" --app-root "+Quote(appRoot)+" --state-dir "+Quote(stateDir)+" --port "+port+" --no-browser --images-root "+Quote(Path.Combine(Program.Root,"assets","pokemon"));
        if(!String.IsNullOrEmpty(selectedProfile))args+=" --profile "+Quote(selectedProfile);if(!String.IsNullOrEmpty(world))args+=" --world "+Quote(world);
        backend=new Process{StartInfo=new ProcessStartInfo(executable,args){UseShellExecute=false,CreateNoWindow=true,WindowStyle=ProcessWindowStyle.Hidden,RedirectStandardOutput=true,RedirectStandardError=true,WorkingDirectory=Program.Root}};
        if(!backend.Start())throw new Exception("Falha ao iniciar o leitor incluído.");
        bool assigned=job.Add(backend);backendPids.Add(backend.Id);evidence["backend_pids"]=backendPids;evidence["backend_pid"]=backend.Id;evidence["backend_job_assigned"]=assigned;
        if(!assigned){backend.Kill();throw new Exception("O Windows não permitiu controlar o ciclo de vida do serviço.");}
        var first=backend.StandardOutput.ReadLineAsync();if(await Task.WhenAny(first,Task.Delay(15000))!=first)throw new Exception("O serviço demorou a iniciar.");string line=await first;
        if(line==null || !line.StartsWith("Painel: http://127.0.0.1:"))throw new Exception("O serviço não iniciou. A porta pode estar ocupada ou a pasta selecionada é inválida. Feche outra instância do Toolkit e tente novamente.");
        url=line.Substring("Painel: ".Length).Trim();url=url.Substring(0,url.LastIndexOf('/'));
        // Drain redirected streams, but never save game paths or command-line data in logs.
        Drain(backend.StandardOutput);Drain(backend.StandardError);
        for(int i=0;i<30;i++){try{var session=await Get("/api/session");token=(string)session["token"];return;}catch{}await Task.Delay(100);}
        throw new Exception("Não foi possível conectar ao serviço local.");
    }
    async void Drain(StreamReader stream){try{while(await stream.ReadLineAsync()!=null){}}catch{}}
    async Task<Dictionary<string,object>> Get(string route){using(var req=new HttpRequestMessage(HttpMethod.Get,url+route)){if(token!=null)req.Headers.Add("X-Toolkit-Token",token);using(var response=await http.SendAsync(req)){response.EnsureSuccessStatusCode();return Program.Json.Deserialize<Dictionary<string,object>>(await response.Content.ReadAsStringAsync());}}}
    async Task Post(string route,object body){using(var req=new HttpRequestMessage(HttpMethod.Post,url+route)){req.Headers.Add("Origin",url);req.Headers.Add("X-Toolkit-Token",token);req.Content=new StringContent(Program.Json.Serialize(body),Encoding.UTF8,"application/json");req.Content.Headers.ContentType=new System.Net.Http.Headers.MediaTypeHeaderValue("application/json");using(var response=await http.SendAsync(req)){response.EnsureSuccessStatusCode();}}}
    async Task StartView(){
        try{CoreWebView2Environment.GetAvailableBrowserVersionString();}catch{throw new Exception("Microsoft Edge WebView2 Runtime não está instalado. Consulte INSTRUCOES-DESKTOP.md. Nenhum download é feito automaticamente.");}
        var options=new CoreWebView2EnvironmentOptions();options.AdditionalBrowserArguments="--disable-background-networking --disable-component-update --disable-sync --no-first-run";
        environment=await CoreWebView2Environment.CreateAsync(null,Path.Combine(appRoot,"BrowserData"),options);
        view=new WebView2{Dock=DockStyle.Fill,DefaultBackgroundColor=Color.FromArgb(11,16,15)};Controls.Add(view);view.BringToFront();menu.BringToFront();
        var task=view.EnsureCoreWebView2Async(environment);if(await Task.WhenAny(task,Task.Delay(20000))!=task)throw new Exception("WebView2 demorou a iniciar.");await task;
        var core=view.CoreWebView2;using(var browser=Process.GetProcessById((int)core.BrowserProcessId)){if(!job.Add(browser))throw new Exception("Não foi possível proteger o encerramento da janela WebView2.");webProcesses[browser.Id]=browser.StartTime.ToUniversalTime().ToFileTimeUtc();evidence["webview_job_assigned"]=true;}core.Settings.AreDevToolsEnabled=false;core.Settings.AreDefaultContextMenusEnabled=false;core.Settings.IsStatusBarEnabled=false;
        core.NavigationStarting+=(s,e)=>{if(e.Uri!="about:blank"&&!e.Uri.StartsWith(url+"/",StringComparison.OrdinalIgnoreCase)){e.Cancel=true;if(e.IsUserInitiated)OpenExternal(e.Uri);}};
        core.NewWindowRequested+=(s,e)=>{e.Handled=true;if(e.IsUserInitiated)OpenExternal(e.Uri);};
        core.PermissionRequested+=(s,e)=>{e.State=CoreWebView2PermissionState.Deny;};
        core.AddWebResourceRequestedFilter("*",CoreWebView2WebResourceContext.All);
        core.WebResourceRequested+=(s,e)=>{if((e.Request.Uri.StartsWith("http:")||e.Request.Uri.StartsWith("https:"))&&!e.Request.Uri.StartsWith(url+"/",StringComparison.OrdinalIgnoreCase))e.Response=environment.CreateWebResourceResponse(new MemoryStream(new byte[0]),403,"Offline","Content-Type: text/plain");};
        core.DownloadStarting+=(s,e)=>{if(Program.Args.ContainsKey("--smoke-result")){e.ResultFilePath=Path.Combine(appRoot,"test-chart.png");e.Handled=true;}};
        core.WebMessageReceived+=async(sender,e)=>{if(busy||closing||!e.Source.StartsWith(url+"/",StringComparison.OrdinalIgnoreCase))return;string command;try{command=e.TryGetWebMessageAsString();}catch{return;}if(command=="choose-world")await ChooseWorld();else if(command=="choose-history")await ChooseHistory();else if(command=="open-images")await OpenImages();};
        RememberWebProcesses();core.NavigationCompleted+=(s,e)=>RememberWebProcesses();status.Visible=false;core.Navigate(url+"/admin.html");
        evidence["webview_version"]=environment.BrowserVersionString;evidence["dedicated_window"]=true;
        // The existing shutdown control also closes the owning desktop window.
        var timer=new System.Windows.Forms.Timer{Interval=1000};timer.Tick+=(s,e)=>{try{if(!busy&&!closing&&backend!=null&&backend.HasExited){timer.Stop();Close();}}catch{}};timer.Start();FormClosed+=(s,e)=>timer.Dispose();
    }
    void OpenExternal(string uri){Uri value;if(Uri.TryCreate(uri,UriKind.Absolute,out value)&&(value.Scheme=="https"||value.Scheme=="http"))try{Process.Start(new ProcessStartInfo(uri){UseShellExecute=true});}catch{}}
    void RememberWebProcesses(){if(environment==null)return;try{foreach(var info in environment.GetProcessInfos()){var p=Process.GetProcessById((int)info.ProcessId);webProcesses[p.Id]=p.StartTime.ToUniversalTime().ToFileTimeUtc();job.Add(p);p.Dispose();}evidence["webview_pids"]=new List<int>(webProcesses.Keys);WriteEvidence();}catch{}}
    void Navigate(string page){if(view!=null&&view.CoreWebView2!=null)view.CoreWebView2.Navigate(url+"/"+page);}
    void SaveSettings(){Directory.CreateDirectory(appRoot);string temp=stateFile+".tmp";File.WriteAllText(temp,Program.Json.Serialize(new Dictionary<string,string>{{"stateDirectory",stateDir},{"world",world}}));if(File.Exists(stateFile))File.Replace(temp,stateFile,null);else File.Move(temp,stateFile);}
    async Task ChooseWorld(){using(var dialog=new FolderBrowserDialog{Description="Selecione o mundo que contém level.dat (somente leitura)",ShowNewFolderButton=false}){if(dialog.ShowDialog(this)!=DialogResult.OK)return;if(!File.Exists(Path.Combine(dialog.SelectedPath,"level.dat"))){MessageBox.Show(this,"A pasta precisa conter level.dat.");return;}await Restart(dialog.SelectedPath,stateDir);}}
    async Task OpenImages(){try{var data=await Get("/api/images");string directory=(string)data["directory"];if(!Directory.Exists(directory)){MessageBox.Show(this,"A pasta não está disponível. Extraia novamente a distribuição completa para restaurar assets/pokemon.");return;}Process.Start(new ProcessStartInfo(directory){UseShellExecute=true});}catch(Exception e){MessageBox.Show(this,"Não foi possível abrir a pasta. "+e.Message);}}
    async Task ChooseHistory(){using(var dialog=new FolderBrowserDialog{Description="Selecione a pasta externa de exportações/histórico existente. Nunca escolha a instalação Minecraft.",ShowNewFolderButton=false}){if(dialog.ShowDialog(this)!=DialogResult.OK)return;await Restart(world,dialog.SelectedPath);}}
    async Task Restart(string nextWorld,string nextState){
        busy=true;menu.Enabled=false;string oldWorld=world,oldState=stateDir;Exception failure=null;
        try{await StopBackend();world=nextWorld;stateDir=nextState;await StartBackend();SaveSettings();Navigate("admin.html");}catch(Exception e){failure=e;}
        if(failure!=null){MessageBox.Show(this,failure.Message,"Seleção não aplicada");world=oldWorld;stateDir=oldState;try{await StopBackend();await StartBackend();Navigate("admin.html");}catch{closeRequested=true;}}
        busy=false;menu.Enabled=true;if(closeRequested)Close();
    }
    async Task StopBackend(){if(backend==null)return;try{if(!backend.HasExited){try{await Post("/api/shutdown",new object());}catch{}bool exited=await Task.Run(()=>backend.WaitForExit(15000));if(!exited){evidence["forced_backend_stop"]=true;backend.Kill();await Task.Run(()=>backend.WaitForExit(5000));}}evidence["backend_stopped"]=backend.HasExited;}catch{}finally{backend.Dispose();backend=null;token=null;}}
    async Task StopAll(){RememberWebProcesses();await StopBackend();try{if(view!=null){view.Dispose();view=null;}environment=null;}catch{}
        for(int i=0;i<30;i++){bool alive=false;foreach(var pair in webProcesses)if(SameProcess(pair.Key,pair.Value))alive=true;if(!alive)break;await Task.Delay(100);}
        foreach(var pair in webProcesses)if(SameProcess(pair.Key,pair.Value))try{Process.GetProcessById(pair.Key).Kill();}catch{}
        job.Dispose();await Task.Delay(200);evidence["closed_cleanly"]=true;evidence["owned_webview_processes_remaining"]=CountRemaining();WriteEvidence();http.Dispose();
    }
    static bool SameProcess(int pid,long start){try{using(var p=Process.GetProcessById(pid))return !p.HasExited&&p.StartTime.ToUniversalTime().ToFileTimeUtc()==start;}catch{return false;}}
    int CountRemaining(){int n=0;foreach(var pair in webProcesses)if(SameProcess(pair.Key,pair.Value))n++;return n;}
    void WriteEvidence(){string path=Program.Get("--smoke-result",null);if(path!=null)try{File.WriteAllText(path,Program.Json.Serialize(evidence));}catch{}}
    async Task ImageProof(string name,string selector,int count){
        string query="document.querySelectorAll("+Program.Json.Serialize(selector+" [data-pokemon-image]")+")";
        await view.CoreWebView2.ExecuteScriptAsync("document.querySelector("+Program.Json.Serialize(selector)+").scrollIntoView({block:'start'});"+"for(const i of "+query+")i.loading='eager';");
        for(int i=0;i<100;i++){if(await view.CoreWebView2.ExecuteScriptAsync("[..."+query+"].length==="+count+"&&[..."+query+"].every(i=>i.complete&&i.naturalWidth===2&&i.getAttribute('src').startsWith('/images/'))")=="true")break;await Task.Delay(100);}
        evidence["images_"+name]=await view.CoreWebView2.ExecuteScriptAsync("[..."+query+"].map(i=>({src:i.getAttribute('src').split('?')[0],width:i.naturalWidth,height:i.naturalHeight,query:JSON.parse(i.dataset.pokemonImage),title:i.title,alt:i.alt,types:[...(i.closest('.admin-mon')?.querySelectorAll('.mon-badges span')||[])].map(t=>t.textContent)}))");
        await view.CoreWebView2.ExecuteScriptAsync("if(!document.getElementById('test-fixture-label')){const p=document.createElement('div');p.id='test-fixture-label';p.textContent='TESTE · dados sintéticos e imagens geométricas temporárias';p.style.cssText='position:fixed;bottom:0;right:0;z-index:99999;background:#133d2a;color:white;padding:8px';document.body.append(p);}");
        using(var capture=File.Create(Path.Combine(appRoot,"images-"+name+".png")))await view.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,capture);
    }
    async Task Smoke(){
        for(int i=0;i<100;i++){string ready=await view.CoreWebView2.ExecuteScriptAsync("document.getElementById('admin-world')?.options.length>0 && document.getElementById('admin-refresh')?.disabled===false");if(ready=="true")break;await Task.Delay(100);}
        string mode=Program.Get("--smoke-mode","first");
        if(mode=="bias"){
            evidence["images_waiting"]=true;WriteEvidence();
            for(int i=0;i<200&&!File.Exists(Path.Combine(appRoot,"images-ready"));i++)await Task.Delay(100);
            await view.CoreWebView2.ExecuteScriptAsync("PokemonImages.refresh(true)");
            await ImageProof("bias-party","#admin-party",3);await ImageProof("bias-pc","#admin-pc",3);
            Navigate("index.html#pokedex");
            for(int i=0;i<100;i++){if(await view.CoreWebView2.ExecuteScriptAsync("!!window.Toolkit?.store && !!document.getElementById('dex-search')")=="true")break;await Task.Delay(100);}
            await view.CoreWebView2.ExecuteScriptAsync("Toolkit.navigate('pokedex');document.getElementById('dex-search').value='goomy';document.getElementById('dex-search').dispatchEvent(new Event('input',{bubbles:true}));");
            for(int i=0;i<100;i++){if(await view.CoreWebView2.ExecuteScriptAsync("document.querySelector('#dex-list h2')?.textContent==='Goomy'")=="true")break;await Task.Delay(100);}
            evidence["bias_dex_setup"]=await view.CoreWebView2.ExecuteScriptAsync("(()=>{try{document.querySelector('#dex-list button').click();const select=document.getElementById('dex-form');select.value=[...select.options].find(o=>o.textContent==='Hisui-Bias').value;select.dispatchEvent(new Event('change'));return 'ok';}catch(e){return e.stack;}})()");

            await ImageProof("bias-dex-base","#dex-description",1);
            evidence["specific_waiting"]=true;WriteEvidence();
            for(int i=0;i<200&&!File.Exists(Path.Combine(appRoot,"images-specific-ready"));i++)await Task.Delay(100);
            await view.CoreWebView2.ExecuteScriptAsync("PokemonImages.refresh(true)");await Task.Delay(300);
            await ImageProof("bias-dex-specific","#dex-description",1);
            Navigate("admin.html");
            for(int i=0;i<100;i++){if(await view.CoreWebView2.ExecuteScriptAsync("document.querySelectorAll('#admin-party .admin-mon').length===3")=="true")break;await Task.Delay(100);}
            await ImageProof("bias-party-specific","#admin-party",3);
            evidence["smoke_done"]=true;RememberWebProcesses();WriteEvidence();closeRequested=true;return;
        }
        if(mode=="images"){
            evidence["images_waiting"]=true;WriteEvidence();
            for(int i=0;i<200&&!File.Exists(Path.Combine(appRoot,"images-ready"));i++)await Task.Delay(100);
            await view.CoreWebView2.ExecuteScriptAsync("PokemonImages.refresh(true)");
            await ImageProof("party","#admin-party",3);
            await ImageProof("pc","#admin-pc",3);
            Navigate("index.html#pokedex");
            for(int i=0;i<100;i++){if(await view.CoreWebView2.ExecuteScriptAsync("!!window.Toolkit?.store && !!document.getElementById('dex-search')")=="true")break;await Task.Delay(100);}
            await view.CoreWebView2.ExecuteScriptAsync("Toolkit.navigate('pokedex');document.getElementById('dex-search').value='bulbasaur';document.getElementById('dex-search').dispatchEvent(new Event('input',{bubbles:true}));");
            await ImageProof("dex-normal","#dex-list",1);
            await view.CoreWebView2.ExecuteScriptAsync("document.querySelector('#dex-list button').click();var s=document.getElementById('dex-capture');s.value='shiny';s.dispatchEvent(new Event('change'));");
            await ImageProof("dex-shiny","#dex-list",1);
            await view.CoreWebView2.ExecuteScriptAsync("document.getElementById('dex-search').value='ponyta';document.getElementById('dex-search').dispatchEvent(new Event('input',{bubbles:true}));");
            await Task.Delay(500);
            await view.CoreWebView2.ExecuteScriptAsync("document.querySelector('#dex-list button').click();var s=document.getElementById('dex-form');s.value=[...s.options].find(o=>o.textContent.toLowerCase()==='galar').value;s.dispatchEvent(new Event('change'));");
            await ImageProof("dex-regional","#dex-description",1);
            evidence["smoke_done"]=true;RememberWebProcesses();WriteEvidence();closeRequested=true;return;
        }
        evidence["admin_loaded"]=await view.CoreWebView2.ExecuteScriptAsync("document.title.includes('Cobbleverse')");
        if(mode=="first"){
            await Post("/api/monitor",new{session_seconds=7,read_seconds=45,manual=(string)null});
            await view.CoreWebView2.ExecuteScriptAsync("localStorage.setItem('desktop-lifecycle-test','preserved');");
        } else evidence["localStorage_preserved"]=await view.CoreWebView2.ExecuteScriptAsync("localStorage.getItem('desktop-lifecycle-test')==='preserved'");
        var state=await Get("/api/monitor");evidence["session_seconds"]=state["session_seconds"];evidence["read_seconds"]=state["read_seconds"];
        if(mode=="first"){
            var session=await Get("/api/session");var worlds=(System.Collections.IList)session["worlds"];if(worlds.Count>0){var w=(Dictionary<string,object>)worlds[0];await Post("/api/refresh",new{world=(string)w["id"]});}
        }
        if(mode=="first" && Program.Args.ContainsKey("--smoke-world")){
            var navigation=new TaskCompletionSource<bool>();EventHandler<CoreWebView2NavigationCompletedEventArgs> completed=(sender,args)=>navigation.TrySetResult(args.IsSuccess);view.CoreWebView2.NavigationCompleted+=completed;
            try{await Restart(Program.Get("--smoke-world",null),stateDir);if(await Task.WhenAny(navigation.Task,Task.Delay(10000))!=navigation.Task||!await navigation.Task)throw new Exception("Página não carregou no ensaio de reinício");}finally{view.CoreWebView2.NavigationCompleted-=completed;}
            for(int i=0;i<100;i++){if(await view.CoreWebView2.ExecuteScriptAsync("document.getElementById('admin-player')?.options.length>0 && document.getElementById('admin-refresh')?.disabled===false")=="true")break;await Task.Delay(100);}
            evidence["manual_world_restart"]=true;
        }
        if(mode=="first"){
            await view.CoreWebView2.ExecuteScriptAsync("(()=>{const s=document.getElementById('admin-world');if(s.options.length>1){s.selectedIndex=s.options.length-1;s.dispatchEvent(new Event('change'));}})()");
            await Task.Delay(400);
            for(int i=0;i<100;i++){if(await view.CoreWebView2.ExecuteScriptAsync("document.getElementById('admin-player')?.options.length>0 && document.getElementById('admin-refresh')?.disabled===false")=="true")break;await Task.Delay(100);}
        }
        var selectedSession=await Get("/api/session");
        evidence["main_list_selection_preserved"]=await view.CoreWebView2.ExecuteScriptAsync("document.getElementById('admin-world').value==="+Program.Json.Serialize(selectedSession["selected_world"]));
        Navigate("index.html");
        for(int i=0;i<100;i++){if(await view.CoreWebView2.ExecuteScriptAsync("!!window.Toolkit?.store")=="true")break;await Task.Delay(100);}
        if(mode=="first")await view.CoreWebView2.ExecuteScriptAsync("Toolkit.store.favorite('Desktop fixture','/pokeedit 1 level=10',{slot:1,level:10});");
        evidence["favorite_preserved"]=await view.CoreWebView2.ExecuteScriptAsync("Toolkit.store.snapshot().favorites.some(f=>f.name==='Desktop fixture')");
        Navigate("admin.html");
        for(int i=0;i<100;i++){if(await view.CoreWebView2.ExecuteScriptAsync("document.getElementById('admin-export')?.disabled===false")=="true")break;await Task.Delay(100);}
        await view.CoreWebView2.ExecuteScriptAsync("document.getElementById('admin-export').click()");
        for(int i=0;i<50&&!File.Exists(Path.Combine(appRoot,"test-chart.png"));i++)await Task.Delay(100);
        evidence["png_exported"]=File.Exists(Path.Combine(appRoot,"test-chart.png"));
        using(var capture=File.Create(Path.Combine(appRoot,"desktop-preview.png")))await view.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,capture);
        WindowState=FormWindowState.Maximized;await Task.Delay(500);
        evidence["maximized_no_horizontal_overflow"]=await view.CoreWebView2.ExecuteScriptAsync("document.documentElement.scrollWidth<=innerWidth");
        using(var capture=File.Create(Path.Combine(appRoot,"desktop-maximized.png")))await view.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,capture);
        WindowState=FormWindowState.Normal;Width=960;Height=800;await Task.Delay(500);
        evidence["reduced_no_horizontal_overflow"]=await view.CoreWebView2.ExecuteScriptAsync("document.documentElement.scrollWidth<=innerWidth");
        using(var capture=File.Create(Path.Combine(appRoot,"desktop-reduced.png")))await view.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,capture);
        evidence["smoke_done"]=true;RememberWebProcesses();WriteEvidence();
        int hold;Int32.TryParse(Program.Get("--smoke-hold-ms","5000"),out hold);await Task.Delay(Math.Min(hold,60000));closeRequested=true;
    }
}
