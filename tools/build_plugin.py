#!/usr/bin/env python3
"""Builds and signs a hack-my-tizen plugin package (docs/ARCHITECTURE.md).

  python3 tools/build_plugin.py <plugin-dir> [-o out.hmtp] [--key private.pem]
  python3 tools/build_plugin.py --init-key        create the signing key pair once (private, never committed)

<plugin-dir> contains plugin.json and the plugin files (bin/, app/, ...). Executables (listed as a process
program) get mode 0755, everything else 0644. The package is written to .local/plugins/<id>-<version>.hmtp.
"""
import sys,json,hashlib,struct,base64,os
from pathlib import Path
from common import ROOT
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
KEY=ROOT/'.private/signing/plugin-signing.pem';PUB=ROOT/'.private/signing/plugin-signing.pub'
def init_key():
 if KEY.exists():sys.exit('key exists: '+str(KEY))
 k=Ed25519PrivateKey.generate();os.umask(0o077);KEY.parent.mkdir(parents=True,exist_ok=True)
 KEY.write_bytes(k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
 PUB.write_bytes(k.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo));print('created',KEY,'and',PUB)
def build(src,out=None,key=KEY):
 src=Path(src);plugin=json.loads((src/'plugin.json').read_text(encoding='utf-8'))
 programs={p['run'][0] for p in plugin.get('processes',[]) if p['run'][0]!='dotnet'}
 files=[];blobs=[]
 for p in sorted(x for x in src.rglob('*') if x.is_file() and x.name!='plugin.json'):
  rel=p.relative_to(src).as_posix();data=p.read_bytes()
  files.append({'path':rel,'size':len(data),'sha256':hashlib.sha256(data).hexdigest(),'mode':'0755' if rel in programs else '0644'});blobs.append(data)
 signed=json.dumps({'plugin':plugin,'files':files},ensure_ascii=False,separators=(',',':'))
 k=serialization.load_pem_private_key(Path(key).read_bytes(),None)
 index=json.dumps({'signed':signed,'signature':base64.b64encode(k.sign(signed.encode())).decode()},separators=(',',':')).encode()
 out=Path(out) if out else ROOT/'.local/plugins'/f"{plugin['id']}-{plugin['version']}.hmtp";out.parent.mkdir(parents=True,exist_ok=True)
 out.write_bytes(b'HMTP1\n'+struct.pack('>I',len(index))+index+b''.join(blobs))
 print(json.dumps({'file':str(out),'id':plugin['id'],'version':plugin['version'],'files':len(files),'bytes':out.stat().st_size,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}))
 return out
if __name__=='__main__':
 a=sys.argv[1:]
 if a==['--init-key']:init_key()
 elif a and not a[0].startswith('-'):
  build(a[0],a[a.index('-o')+1] if '-o' in a else None,a[a.index('--key')+1] if '--key' in a else KEY)
 else:sys.exit(__doc__)
