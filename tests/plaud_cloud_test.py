"""Read-only MCP protocol checked against a synthetic stdio peer, never PLAUD."""
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from plaud_cloud import PlaudMCPClient, LinkError

PEER='''import json,sys
for line in sys.stdin:
 r=json.loads(line)
 if 'id' not in r:continue
 if r['method']=='initialize':v={'protocolVersion':'2025-03-26','capabilities':{'tools':{}},'serverInfo':{'name':'synthetic','version':'1'}}
 elif r['method']=='tools/list':v={'tools':[{'name':'get_transcript','inputSchema':{'type':'object','required':['id']}},{'name':'delete_recording','inputSchema':{}},{'name':'read_content','inputSchema':{'type':'object','required':['content_id']}}]}
 else:v={'structuredContent':{'text':'Synthetic transcript'},'content':[]}
 print(json.dumps({'jsonrpc':'2.0','id':r['id'],'result':v}),flush=True)
'''
class CloudTest(unittest.TestCase):
 def test_no_default_connection(self):
  c=PlaudMCPClient();self.assertIsNone(c.process)
  with self.assertRaises(LinkError):c.connect()
 def test_discovers_actual_read_tools_rejects_mutations_and_wrong_schema(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'peer.py';p.write_text(PEER);c=PlaudMCPClient([sys.executable,str(p)])
   try:
    self.assertEqual(set(c.connect()),{'get_transcript','read_content'})
    with self.assertRaises(LinkError):c.read('delete_recording',{})
    with self.assertRaises(LinkError):c.read('get_transcript',{'file_id':'wrong'})
    self.assertEqual(c.read('get_transcript',{'id':'synthetic'})['structuredContent']['text'],'Synthetic transcript')
   finally:c.close()
if __name__=='__main__':unittest.main()
