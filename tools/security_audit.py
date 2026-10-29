#!/usr/bin/env python3
"""Verify git add behavior in a disposable index; never touch the user's Git index or commit."""
import tempfile,subprocess,json,pathlib,os,sys
from common import ROOT
import git_guard
os.umask(0o077)
def main():
 with tempfile.TemporaryDirectory(dir=ROOT/'.local',prefix='git-audit-') as temp:
  repo=pathlib.Path(temp)/'repo.git';subprocess.run(['git','init','--bare','-q',str(repo)],check=True)
  command=['git','--git-dir='+str(repo),'--work-tree='+str(ROOT)]
  subprocess.run(command+['add','--all'],cwd=ROOT,check=True)
  files=subprocess.check_output(command+['ls-files','-z']).decode().split('\0');files=[x for x in files if x]
  values=git_guard.known_secrets()
  for name in files:
   reason=git_guard.check(name,(ROOT/name).read_bytes(),values)
   if reason:raise RuntimeError('Unsicherer Git-Kandidat: '+name+' ('+reason+')')
  critical=[str(p.relative_to(ROOT)) for folder in ['.private','dist'] for p in (ROOT/folder).rglob('*') if p.is_file()]
  critical+=['.local/toolchain/dotnet/dotnet','.local/stage/ui/js/runner-config.js','.local/stage/helper/service/control-token.txt']
  for name in critical:
   result=subprocess.run(command+['check-ignore','--no-index','-q','--',name],cwd=ROOT)
   if result.returncode!=0:raise RuntimeError('Nicht ignoriert: '+name)
  # Known local keys must be detected even if pasted into a public source filename.
  for p in (ROOT/'.private/secrets').glob('*token.txt'):
   assert git_guard.check('src/accidental-copy.js',p.read_bytes().strip(),values)
  fixture=ROOT/'.private/audit-only-key.p12'
  try:
   fixture.write_bytes(b'synthetic test data, no certificate')
   subprocess.run(command+['add','-f','--',str(fixture.relative_to(ROOT))],cwd=ROOT,check=True)
   env={**os.environ,'GIT_DIR':str(repo),'GIT_WORK_TREE':str(ROOT)}
   r=subprocess.run([sys.executable,str(ROOT/'tools/git_guard.py'),'--staged'],cwd=ROOT,env=env,capture_output=True,text=True)
   assert r.returncode!=0 and 'audit-only-key.p12' in r.stdout
  finally:fixture.unlink(missing_ok=True)
  for folder in ['.private','.local','dist']:
   assert (ROOT/folder).stat().st_mode&0o077==0,folder+' muss Modus 700 haben'
  for p in (ROOT/'.private/signing').iterdir():
   if p.is_file():assert p.stat().st_mode&0o077==0
  result={'ordinaryGitAddCandidates':len(files),'criticalFilesIgnored':len(critical),'knownTokenLeakBlocked':True,'forcedDummyKeyBlockedByGuard':True,'privateTopDirectoriesMode700':True,'userGitIndexTouched':False,'commitCreated':False}
  (ROOT/'.local/security-audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
