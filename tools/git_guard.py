#!/usr/bin/env python3
"""Reject private/generated files and known local secrets without printing secret values."""
import argparse,json,re,subprocess,sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PRIVATE
# Checks the repository it runs in (pre-commit hook: current directory), the SDK itself or one using it as "sdk".
ROOT=Path(subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True).stdout.strip() or Path(__file__).resolve().parent.parent)
ALLOWED={'src','tools','tests','config','licenses','docs','githooks','client','overlay'}
TOP={'AGENTS.md','agents.md','README.md','SECURITY.md','LICENSE','Makefile','.gitignore','.gitmodules','sdk','plugin.json','NOTICE'}
BAD_SUFFIXES={'.p12','.pfx','.pem','.key','.jks','.keystore','.cer','.crt','.wgt','.tpk','.dll','.exe','.zip','.nupkg','.pyc','.log'}
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args],stderr=subprocess.DEVNULL)
def known_secrets():
 values=set()
 for folder in [PRIVATE/'signing',PRIVATE/'secrets']:
  for p in folder.glob('*.txt'):
   try:
    value=p.read_text().strip()
    if len(value)>=8:values.add(value.encode())
   except UnicodeError:pass
 def collect(x):
  if isinstance(x,dict):
   for k,v in x.items():
    if any(word in k.lower() for word in ['password','token','secret','clientkey','psk']) and isinstance(v,str) and len(v)>=12 and not v.endswith('.txt'):values.add(v.encode())
    collect(v)
  elif isinstance(x,list):
   for v in x:collect(v)
 for p in (PRIVATE/'backups').rglob('*.json'):
  try:collect(json.loads(p.read_text()))
  except (ValueError,UnicodeError):pass
 values.difference_update({b'hyperhdr',b'author_test',b'tizenpkcs12passfordsigner'})
 for p in (PRIVATE/'signing').glob('*.p12'):values.add(p.read_bytes())
 return values
def check(path,data,values):
 p=Path(path);parts=p.parts;lower=path.lower()
 if not parts or (parts[0] not in ALLOWED and path not in TOP):return 'nicht freigegebener Projektbereich'
 if any(n.lower() in {'.private','.local','private','local','dist','backups','bin','obj','node_modules','__pycache__'} for n in parts):return 'privater oder generierter Bereich'
 if p.suffix.lower() in BAD_SUFFIXES or p.name in ['runner-config.js','author-signature.xml'] or re.fullmatch(r'signature\d+\.xml',p.name):return 'Signatur, Schlüssel oder Build-Datei'
 if '.env'==p.name or p.name.startswith('.env.') or re.search(r'(password|token).*\.txt$',p.name,re.I):return 'Zugangsdaten-Datei'
 if re.search(rb'-----BEGIN (?:RSA |EC )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/=\r\n]{32,}',data):return 'privater PEM-Schlüssel'
 if any(v in data for v in values):return 'bekanntes lokales Geheimnis'
 return None
def main():
 p=argparse.ArgumentParser();p.add_argument('--install',action='store_true');p.add_argument('--staged',action='store_true');p.add_argument('--public',action='store_true');a=p.parse_args();values=known_secrets();errors=[]
 if a.public:
  paths=[q for name in ALLOWED for q in (ROOT/name).rglob('*') if q.is_file() and not any(x in ['obj','bin','__pycache__'] for x in q.parts)]
  paths += [ROOT/n for n in TOP if (ROOT/n).is_file()]
  items=[(str(q.relative_to(ROOT)),q.read_bytes()) for q in paths]
 else:
  try:names=git('diff','--cached','--name-only','--diff-filter=ACMR','-z').decode().split('\0')
  except subprocess.CalledProcessError:raise SystemExit('Kein initialisiertes Git-Repository. --public prüft Quellcode ohne Git.')
  # Submodule pointers (the SDK) are commits, not files.
  links={l.split('\t',1)[1] for l in git('ls-files','-s').decode().splitlines() if l.startswith('160000 ')}
  items=[(n,git('show',':'+n)) for n in names if n and n not in links]
 for path,data in items:
  reason=check(path,data,values)
  if reason:errors.append((path,reason))
 if errors:
  for path,reason in errors:print('BLOCKIERT:',path,'–',reason)
  raise SystemExit(1)
 if a.install:git('config','--local','core.hooksPath',str(Path(__file__).resolve().parent.parent/'githooks'));print('Pre-Commit-Guard aktiviert.')
 print('PASS: geprüfte Dateien enthalten keine erkannten lokalen Geheimnisse oder ausgeschlossenen Dateitypen.')
if __name__=='__main__':main()
