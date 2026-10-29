from pathlib import Path
import os,json,subprocess
ROOT=Path(__file__).resolve().parent.parent
SETTINGS=ROOT/'.private/settings.json'
def settings():
 if not SETTINGS.exists():raise RuntimeError('Fehlt: .private/settings.json; siehe README.md')
 return json.loads(SETTINGS.read_text())
def secret(name):return (ROOT/'.private/secrets'/name).read_text().strip()
def environment():
 env=os.environ.copy();base=ROOT/'.local'
 for name in ['dotnet-home','xdg','tmp','logs']: (base/name).mkdir(parents=True,exist_ok=True)
 env.update({k:str(v) for k,v in {'DOTNET_CLI_HOME':base/'dotnet-home','XDG_DATA_HOME':base/'xdg','TMPDIR':base/'tmp','NUGET_PACKAGES':base/'nuget','DOTNET_CLI_TELEMETRY_OPTOUT':'1','DOTNET_SKIP_FIRST_TIME_EXPERIENCE':'1'}.items()})
 return env
def dotnet():
 p=ROOT/'.local/toolchain/dotnet/dotnet'
 return str(p) if p.exists() else 'dotnet'
def sensitive_values():
 values=[]
 for folder in [ROOT/'.private/signing',ROOT/'.private/secrets']:
  for p in folder.glob('*.txt'):
   try:
    v=p.read_text().strip()
    if len(v)>=8:values.append(v)
   except UnicodeError:pass
 return values
def redact(s):
 for v in sensitive_values():s=s.replace(v,'[VERTRAULICH]')
 return s
def run(args,env=None,log='build.log'):
 r=subprocess.run([str(a) for a in args],cwd=ROOT,env=env or environment(),capture_output=True,text=True)
 output=redact(r.stdout+r.stderr);path=ROOT/'.local/logs'/log;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(output);path.chmod(0o600)
 if r.returncode:raise RuntimeError('Befehl fehlgeschlagen; siehe '+str(path.relative_to(ROOT))+'\n'+output[-2500:])
 return output
