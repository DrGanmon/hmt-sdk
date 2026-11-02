from pathlib import Path
import os,json,subprocess
# Paths of the hack-my-tizen workspace (README.md): the repositories sit next to private/ (settings, secrets,
# signing keys, backups), local/ (toolchain, caches, builds, logs) and dist/ (built packages), marked by
# .hmt-workspace. None of those three is part of any repository.
SDK=Path(__file__).resolve().parent.parent
# Repository that uses the SDK (as submodule "sdk"), or the SDK itself.
ROOT=SDK.parent if SDK.name=='sdk' else SDK
WORKSPACE=next((p for p in [ROOT,*ROOT.parents] if (p/'.hmt-workspace').exists()),ROOT.parent)
PRIVATE=WORKSPACE/'private';LOCAL=WORKSPACE/'local';DIST=WORKSPACE/'dist'
NUGET_CONFIG=SDK/'config/NuGet.offline.config'
SETTINGS=PRIVATE/'settings.json'
def settings():
 if not SETTINGS.exists():raise RuntimeError('Fehlt: '+str(SETTINGS)+'; siehe README.md des SDK')
 return json.loads(SETTINGS.read_text())
def secret(name):return (PRIVATE/'secrets'/name).read_text().strip()
# Paths in settings.json (signing files) are relative to the workspace.
def workspace_path(p):return WORKSPACE/p
def environment():
 env=os.environ.copy();base=LOCAL
 for name in ['dotnet-home','xdg','tmp','logs']: (base/name).mkdir(parents=True,exist_ok=True)
 env.update({k:str(v) for k,v in {'DOTNET_CLI_HOME':base/'dotnet-home','XDG_DATA_HOME':base/'xdg','TMPDIR':base/'tmp','NUGET_PACKAGES':base/'nuget','DOTNET_CLI_TELEMETRY_OPTOUT':'1','DOTNET_SKIP_FIRST_TIME_EXPERIENCE':'1'}.items()})
 return env
def dotnet():
 p=LOCAL/'toolchain/dotnet/dotnet'
 return str(p) if p.exists() else 'dotnet'
def sensitive_values():
 values=[]
 for folder in [PRIVATE/'signing',PRIVATE/'secrets']:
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
 output=redact(r.stdout+r.stderr);path=LOCAL/'logs'/log;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(output);path.chmod(0o600)
 if r.returncode:raise RuntimeError('Befehl fehlgeschlagen; siehe '+str(path)+'\n'+output[-2500:])
 return output
