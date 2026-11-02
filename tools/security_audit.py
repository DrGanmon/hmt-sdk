#!/usr/bin/env python3
"""Verify git add behavior of the current repository in a disposable index; never touch its Git index or commit.

Private data (private/), local builds (local/) and packages (dist/) live outside every repository in the workspace,
so the audit checks that a plain `git add --all` only collects files the guard accepts, that known local secrets
and forced key files are blocked, and that the three workspace folders are private (mode 700).
"""
import tempfile,subprocess,json,pathlib,os,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from common import PRIVATE,LOCAL,DIST
import git_guard
ROOT=git_guard.ROOT
os.umask(0o077)
def main():
 LOCAL.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=LOCAL,prefix='git-audit-') as temp:
  repo=pathlib.Path(temp)/'repo.git';subprocess.run(['git','init','--bare','-q',str(repo)],check=True)
  command=['git','--git-dir='+str(repo),'--work-tree='+str(ROOT)]
  # The SDK submodule shows up as an embedded repository there; git's warning about it is expected.
  subprocess.run(command+['-c','advice.addEmbeddedRepo=false','add','--all'],cwd=ROOT,check=True,stderr=subprocess.DEVNULL)
  files=subprocess.check_output(command+['ls-files','-z']).decode().split('\0');files=[x for x in files if x]
  values=git_guard.known_secrets()
  for name in files:
   p=ROOT/name
   if p.is_dir():continue
   reason=git_guard.check(name,p.read_bytes(),values)
   if reason:raise RuntimeError('Unsicherer Git-Kandidat: '+name+' ('+reason+')')
  for folder in [PRIVATE,LOCAL,DIST]:
   assert ROOT not in folder.parents and folder!=ROOT,str(folder)+' liegt im Repository'
  # Known local keys must be detected even if pasted into a public source filename.
  for p in (PRIVATE/'secrets').glob('*token.txt'):
   assert git_guard.check('src/accidental-copy.js',p.read_bytes().strip(),values)
  fixture=ROOT/'audit-only-key.p12'
  try:
   fixture.write_bytes(b'synthetic test data, no certificate')
   subprocess.run(command+['add','-f','--',fixture.name],cwd=ROOT,check=True)
   env={**os.environ,'GIT_DIR':str(repo),'GIT_WORK_TREE':str(ROOT)}
   r=subprocess.run([sys.executable,str(pathlib.Path(git_guard.__file__).resolve()),'--staged'],cwd=ROOT,env=env,capture_output=True,text=True)
   assert r.returncode!=0 and 'audit-only-key.p12' in r.stdout
  finally:fixture.unlink(missing_ok=True)
  for folder in [PRIVATE,LOCAL,DIST]:
   if folder.exists():assert folder.stat().st_mode&0o077==0,str(folder)+' muss Modus 700 haben'
  for p in (PRIVATE/'signing').iterdir() if (PRIVATE/'signing').exists() else []:
   if p.is_file():assert p.stat().st_mode&0o077==0
  result={'repository':ROOT.name,'ordinaryGitAddCandidates':len(files),'privateDataOutsideRepository':True,'knownTokenLeakBlocked':True,'forcedDummyKeyBlockedByGuard':True,'workspaceFoldersMode700':True,'userGitIndexTouched':False}
  (LOCAL/('security-audit-'+ROOT.name+'.json')).write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
