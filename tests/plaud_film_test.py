"""Synthetic frame boundary and measured-time encoding contract; no real media."""
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from plaud_routes import PlaudRoutes
class Handler:
 def __init__(self,path,data):
  self.path=path;self.rfile=io.BytesIO(data);self.headers={'Content-Length':str(len(data))};self.result=None
 def _json(self,status,data):self.result=(status,data)
 def _error(self,status,data):self.result=(status,{'error':data})

def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
PNG=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1920,1080,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+b'\0'*5760)*1080))+chunk(b'IEND',b'')
class FilmTest(unittest.TestCase):
 def test_validated_frames_and_relative_durations(self):
  with tempfile.TemporaryDirectory() as d:
   routes=PlaudRoutes(Path(__file__).resolve().parents[1],Path(d));routes.link.dispatch('enable',{'enabled':True})
   def call(path,payload):
    data=payload if isinstance(payload,bytes) else json.dumps(payload).encode();h=Handler(path,data);routes.post(h,path.split('?')[0]);return h.result
   def encode(command,**kwargs):Path(command[-1]).write_bytes(b'synthetic encoding result')
   with patch('shutil.which',return_value='/synthetic/ffmpeg'),patch('plaud_routes.subprocess.run',side_effect=encode):
    code,r=call('/api/plaud/film/start',{'mode':'plaud'});self.assertEqual(code,201);job=r['jobId']
    self.assertEqual(call('/api/plaud/film/frame?id='+job+'&at=0',b'not PNG')[0],400)
    self.assertEqual(call('/api/plaud/film/frame?id='+job+'&at=0',PNG)[0],201)
    self.assertEqual(call('/api/plaud/film/frame?id='+job+'&at=0',PNG)[0],400)
    self.assertEqual(call('/api/plaud/film/frame?id='+job+'&at=200',PNG)[0],201)
    self.assertTrue(routes.busy())
    code,r=call('/api/plaud/film/finish?id='+job,{'seconds':.5,'source':'synthetic','events':[],'actions':[],'canvas':[1920,1080],'note_text':'must not enter receipt'})
    self.assertEqual(code,201)
    receipt=json.loads((routes.link.root/'videos'/r['receipt']).read_text())
    self.assertNotIn('note_text',receipt);self.assertEqual(len(receipt['frames']),2)
    concat=next((routes.link.root/'videos').glob('frames-*/frames.ffconcat')).read_text()
    self.assertIn('duration 0.200000',concat);self.assertIn('duration 0.300000',concat)
    self.assertFalse(routes.busy())
if __name__=='__main__':unittest.main()
