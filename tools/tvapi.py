#!/usr/bin/env python3
"""Client for the hack-my-tizen server on the TV (admin API with the private control token).

  from tvapi import api,upload
  api('plugins',method='GET');api('sdk-exec',{'command':'...'});upload(path)   # stages a file on the TV
"""
import json,base64,urllib.request,urllib.error,os
from common import settings,secret,redact
os.umask(0o077)
def api(action,data=None,method=None):
 cfg=settings();q=urllib.request.Request('http://'+cfg['tv_ip']+':8097/'+action,headers={'Authorization':'Bearer '+secret('control-token.txt'),'Content-Type':'application/json'},data=json.dumps(data).encode() if data is not None else None,method=method or ('GET' if action.endswith('status') else 'POST'))
 try:
  with urllib.request.urlopen(q,timeout=60) as r:return json.load(r)
 except urllib.error.HTTPError as e:raise RuntimeError(redact(e.read().decode())) from None
def upload(path):return api('stage',{'name':path.name,'data':base64.b64encode(path.read_bytes()).decode()})
