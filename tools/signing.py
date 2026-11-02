#!/usr/bin/env python3
"""Tizen signing identities from private/signing (paths in private/settings.json, relative to the workspace)."""
import subprocess,ssl
from common import WORKSPACE
# Public certificate (DER) of a PKCS#12 file; the password is read by openssl from its file, never printed.
def public_certificate(path,password):
 r=subprocess.run(['openssl','pkcs12','-in',str(WORKSPACE/path),'-passin','file:'+str(WORKSPACE/password),'-clcerts','-nokeys'],capture_output=True,text=True)
 if r.returncode:r=subprocess.run(['openssl','pkcs12','-legacy','-in',str(WORKSPACE/path),'-passin','file:'+str(WORKSPACE/password),'-clcerts','-nokeys'],capture_output=True,text=True)
 if r.returncode:raise RuntimeError('Zertifikat lässt sich nicht lesen; keine Kennwortausgabe')
 p=r.stdout.index('-----BEGIN CERTIFICATE-----');return ssl.PEM_cert_to_DER_cert(r.stdout[p:])
