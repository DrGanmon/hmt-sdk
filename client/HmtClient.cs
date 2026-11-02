using System;
using System.Collections.Concurrent;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
// Client for the hack-my-tizen core (docs/ARCHITECTURE.md), shared by the plugin programs: process token, register
// with the plugin's UI description and a local webhook (the core pushes settings and events there, authenticated
// with the process token), heartbeat, secrets and overlay calls. Without a working webhook it long-polls instead;
// events arrive on exactly one of the two paths.
sealed class HmtClient {
 public static bool Active=>Environment.GetEnvironmentVariable("HMT_ROOT")!=null;
 public readonly string Root,Plugin,Process;public JsonElement Settings;
 readonly string server="http://127.0.0.1:8097",token;long since;HttpListener listener;string webhook;
 readonly HttpClient http=new HttpClient(new HttpClientHandler{UseProxy=false}){Timeout=TimeSpan.FromSeconds(40)};
 readonly BlockingCollection<JsonElement> pushed=new BlockingCollection<JsonElement>(200);
 public HmtClient(string plugin,string process){
  Root=Environment.GetEnvironmentVariable("HMT_ROOT")??throw new Exception("HMT_ROOT missing");
  Plugin=Environment.GetEnvironmentVariable("HMT_PLUGIN")??plugin;Process=Environment.GetEnvironmentVariable("HMT_PROCESS")??process;
  token=File.ReadAllText(Path.Combine(Root,"secrets",Plugin,".token-"+Process)).Trim();
 }
 public JsonElement Call(HttpMethod method,string path,object body=null){
  using var req=new HttpRequestMessage(method,server+path);req.Headers.Authorization=new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer",token);
  if(body!=null)req.Content=new StringContent(JsonSerializer.Serialize(body),Encoding.UTF8,"application/json");
  using var r=http.SendAsync(req).GetAwaiter().GetResult();var text=r.Content.ReadAsStringAsync().GetAwaiter().GetResult();
  if(!r.IsSuccessStatusCode)throw new HmtException((int)r.StatusCode,text);
  return JsonDocument.Parse(text).RootElement.Clone();
 }
 public void Fire(string path,object body)=>Task.Run(()=>{try{Call(HttpMethod.Post,path,body);}catch(Exception e){Console.WriteLine("HMT_CALL_ERROR "+path+" "+e.Message);}});
 // Local webhook on a free port of 127.0.0.1; only requests with this process's token are accepted.
 void StartWebhook(){
  try{
   var probe=new System.Net.Sockets.TcpListener(IPAddress.Loopback,0);probe.Start();int port=((IPEndPoint)probe.LocalEndpoint).Port;probe.Stop();
   listener=new HttpListener();listener.Prefixes.Add("http://127.0.0.1:"+port+"/hmt/");listener.Start();webhook="http://127.0.0.1:"+port+"/hmt/";
   new Thread(()=>{while(listener.IsListening){try{var ctx=listener.GetContext();
    if(ctx.Request.HttpMethod!="POST"||ctx.Request.Headers["Authorization"]!="Bearer "+token){ctx.Response.StatusCode=401;ctx.Response.Close();continue;}
    using(var reader=new StreamReader(ctx.Request.InputStream,Encoding.UTF8)){var text=reader.ReadToEnd();if(text.Length<65536)pushed.TryAdd(JsonDocument.Parse(text).RootElement.Clone());}
    ctx.Response.StatusCode=200;ctx.Response.Close();}catch(Exception e){if(listener.IsListening)Console.WriteLine("HMT_WEBHOOK_ERROR "+e.Message);}}}){IsBackground=true,Name="hmt-webhook"}.Start();
  }catch(Exception e){Console.WriteLine("HMT_WEBHOOK_UNAVAILABLE "+e.Message);listener=null;webhook=null;}
 }
 public JsonElement Register(string version,string[] capabilities,object ui){
  if(webhook==null)StartWebhook();
  var reg=Call(HttpMethod.Post,"/hmt/v1/register",new{pid=System.Diagnostics.Process.GetCurrentProcess().Id,version,capabilities,ui,webhook});
  if(reg.TryGetProperty("settings",out var s))Settings=s;if(reg.TryGetProperty("since",out var n))since=n.GetInt64();
  Console.WriteLine("HMT_REGISTERED "+Plugin+"/"+Process+" webhook="+(webhook!=null));return reg;
 }
 // Events from the webhook, or by long-poll when no webhook could be opened. Unauthorized → revoked (exit).
 public void StartEvents(Action<string,string,JsonElement> onEvent,Action revoked){
  new Thread(()=>{
   if(webhook!=null){foreach(var e in pushed.GetConsumingEnumerable())Dispatch(e,onEvent);return;}
   while(true){try{var r=Call(HttpMethod.Get,"/hmt/v1/events?since="+since+"&wait=25");since=r.GetProperty("last").GetInt64();foreach(var e in r.GetProperty("events").EnumerateArray())Dispatch(e,onEvent);}
    catch(HmtException e)when(e.Status==401){revoked();return;}catch(Exception){Thread.Sleep(5000);}}
  }){IsBackground=true,Name="hmt-events"}.Start();
 }
 static void Dispatch(JsonElement e,Action<string,string,JsonElement> onEvent){try{onEvent(e.GetProperty("type").GetString(),e.GetProperty("source").GetString(),e.TryGetProperty("data",out var d)?d:default);}catch(Exception x){Console.WriteLine("HMT_EVENT_ERROR "+x.Message);}}
 public void StartHeartbeat(Func<object> status,int seconds,Action revoked){
  new Thread(()=>{while(true){Thread.Sleep(seconds*1000);try{Call(HttpMethod.Post,"/hmt/v1/heartbeat",new{status=status()});}catch(HmtException e)when(e.Status==401){revoked();return;}catch(Exception e){Console.WriteLine("HMT_HEARTBEAT_ERROR "+e.Message);}}}){IsBackground=true,Name="hmt-heartbeat"}.Start();
 }
 // Secret broker: own or granted secrets (null when not set); values only stay in this process's memory.
 public string Secret(string owner,string name){try{return Call(HttpMethod.Get,"/hmt/v1/secrets/"+owner+"/"+name).GetProperty("value").GetString();}catch(HmtException e)when(e.Status==404){return null;}}
 public void StoreSecret(string name,string value)=>Call(HttpMethod.Post,"/hmt/v1/secrets/"+name,new{value});
 public string S(string k,string d="")=>Settings.ValueKind==JsonValueKind.Object&&Settings.TryGetProperty(k,out var v)&&v.ValueKind==JsonValueKind.String?v.GetString():d;
 public int I(string k,int d)=>Settings.ValueKind==JsonValueKind.Object&&Settings.TryGetProperty(k,out var v)&&v.TryGetInt32(out int n)?n:d;
 public double N(string k,double d)=>Settings.ValueKind==JsonValueKind.Object&&Settings.TryGetProperty(k,out var v)&&v.TryGetDouble(out double n)?n:d;
 public bool B(string k)=>Settings.ValueKind==JsonValueKind.Object&&Settings.TryGetProperty(k,out var v)&&v.ValueKind==JsonValueKind.True;
}
sealed class HmtException:Exception{public readonly int Status;public HmtException(int status,string text):base("server "+status+" "+text){Status=status;}}
