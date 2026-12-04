"""Optional read-only official MCP transport. Constructing it never starts a client.
Live login/import remains a separate physical acceptance step. No token files read.
"""
import json
import queue
import subprocess
import threading
import time
from plaud_link import LinkError

PACKAGE = '@plaud-ai/mcp@0.3.16'
READ_TOOLS = frozenset(('get_current_user','list_files','get_file','get_note','get_transcript',
    'list_recordings','list_folder','get_node','get_recording','read_content','batch_read',
    'get_recording_status','search_recordings','search_files'))


class PlaudMCPClient:
    def __init__(self, command=None):
        # Explicit trusted host configuration only; never accept argv from HTTP.
        self.command = command
        self.process = None
        self.sequence = 0
        self.messages = queue.Queue()
        self.tools = {}
        self.lock = threading.Lock()

    def connect(self):
        if not self.command:
            raise LinkError('CAPABILITY_UNAVAILABLE', 'Official PLAUD MCP client not configured')
        if self.process:
            return list(self.tools)
        self.process = subprocess.Popen(self.command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL,text=True,bufsize=1)
        process = self.process
        def read():
            try:
                while True:
                    line=process.stdout.readline(4*1024*1024+1)
                    if not line:break
                    if len(line)>4*1024*1024:
                        self.messages.put({'transport_error':True});break
                    try:self.messages.put(json.loads(line))
                    except ValueError:continue
            finally:self.messages.put({'transport_error':True})
        threading.Thread(target=read,daemon=True).start()
        try:
            self.rpc('initialize',{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'pocket-os-companion','version':'1'}})
            self._send({'jsonrpc':'2.0','method':'notifications/initialized'})
            result=self.rpc('tools/list',{})
            for tool in result.get('tools',[]):
                if tool.get('name') in READ_TOOLS:self.tools[tool['name']]=tool
            return list(self.tools)
        except Exception:
            self.close();raise

    def _send(self,value):
        self.process.stdin.write(json.dumps(value)+'\n');self.process.stdin.flush()

    def rpc(self,method,params):
        with self.lock:
            self.sequence+=1;seq=self.sequence
            deadline=time.monotonic()+15
            self._send({'jsonrpc':'2.0','id':seq,'method':method,'params':params})
            for _ in range(100):
                try:message=self.messages.get(timeout=max(.01,deadline-time.monotonic()))
                except queue.Empty as exc:raise LinkError('OFFLINE','Official client timed out; no result assumed') from exc
                if message.get('transport_error'):raise LinkError('OFFLINE','Official client stopped')
                if message.get('id')!=seq:continue
                if 'error' in message:raise LinkError('AUTH_REQUIRED','Official client rejected the read; authorization or schema must be checked')
                result=message.get('result')
                if not isinstance(result,dict):raise LinkError('PROVIDER_PROTOCOL','Expected structured MCP result')
                return result
            raise LinkError('PROVIDER_PROTOCOL','Too many unrelated messages')

    def read(self,name,arguments):
        if name not in READ_TOOLS or name not in self.tools:
            raise LinkError('CAPABILITY_UNAVAILABLE','Read tool unavailable for this account/client version')
        if not isinstance(arguments,dict):raise LinkError('INVALID_ARGUMENT','Arguments object required')
        schema=self.tools[name].get('inputSchema',{})
        required=schema.get('required',[])
        if any(key not in arguments for key in required):raise LinkError('INVALID_ARGUMENT','Required tool arguments missing')
        result=self.rpc('tools/call',{'name':name,'arguments':arguments})
        if result.get('isError'):raise LinkError('PROVIDER_REJECTED','Provider did not return usable content')
        return result

    def close(self):
        if self.process:
            self.process.terminate()
            try:self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
            self.process.stdin.close();self.process.stdout.close()
        self.process=None;self.tools={}
