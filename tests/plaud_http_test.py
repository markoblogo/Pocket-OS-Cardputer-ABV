"""Companion extension boundary with disposable storage, synthetic content only."""
import importlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import urllib.error
import urllib.request
import zipfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
with tempfile.TemporaryDirectory() as d:
 root=Path(d)
 with patch.dict(os.environ,{'ABVX_PROJECT_ROOT':str(root),'ABVX_BACKUP_ROOT':str(root/'backup'),'CARDPUTER_LOCAL_MODEL_URL':'http://127.0.0.1:1'}):
  app=importlib.import_module('abvx_companion_app');app.usb_ports=lambda:[]
  server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
  base='http://127.0.0.1:'+str(server.server_address[1])
  def request(path,payload=None,authorized=True,origin=None):
   headers={'X-ABVX-Token':app.STATE.token} if authorized else {}
   if origin:headers['Origin']=origin
   req=urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),headers=headers)
   try:r=urllib.request.urlopen(req,timeout=5)
   except urllib.error.HTTPError as e:r=e
   with r:return r.code,r.read()
  def post(op,**p):return request('/api/plaud/'+op,p)
  try:
   assert request('/studio/')[0]==200
   assert request('/api/plaud/state',authorized=False)[0]==403
   assert request('/api/plaud/enable',{'enabled':True},origin='https://untrusted.invalid')[0]==403
   assert not (root/'backup/PlaudLink').exists()
   assert post('enable',enabled=True)[0]==200
   status,data=post('session',title='Synthetic session',requestId='request-session');sid=json.loads(data)['result']['sessionId'];assert status==200
   p={'recordingId':'synthetic','parts':{'transcript':'Synthetic transcript','summary':'Synthetic summary'},'sessionId':sid}
   assert post('import',requestId='request-import-1',**p)[0]==200
   assert post('import',requestId='request-import-2',**p)[0]==200
   snapshot=json.loads(request('/api/plaud/state')[1]);assert len(snapshot['artifacts'])==2
   aid=next(k for k,a in snapshot['artifacts'].items() if a['kind']=='transcript')
   assert request('/api/plaud/artifact?id='+aid,authorized=False)[0]==403
   assert request('/api/plaud/artifact?id='+aid)==(200,b'Synthetic transcript')
   assert request('/api/plaud/artifact?id=../../SECRET')[0] in (400,404)
   assert post('cardputer/import-notes',sessionId=sid)[0]==400
   status,data=request('/api/plaud/export?id='+sid);assert status==200
   with zipfile.ZipFile(io.BytesIO(data)) as z:
    assert len(z.namelist())==3 and 'Synthetic transcript' in z.read('session.md').decode()
   assert json.loads(request('/api/plaud/cloud')[1])['state']=='NOT_CONNECTED'
   assert post('capture',sourceId='plaud_cloud',action='start',requestId='request-physical')[0]==400
   assert post('capture',sourceId='plaud_fixture',action='start',requestId='request-start')[0]==200
   assert json.loads(request('/api/status')[1])['job']['state']=='RUNNING'
   assert request('/api/shutdown',{})[0]==400
   assert post('capture',sourceId='plaud_fixture',action='stop',requestId='request-stop')[0]==200
   assert request('/studio/assets/../../SECRET')[0] in (400,404)
   print('PLAUD HTTP: token/origin, verified artifact reads, owned-board guard, import dedupe, portable export, busy shutdown PASS')
  finally:server.shutdown();server.server_close();app.PLAUD.close()
