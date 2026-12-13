"""Synthetic session, interruption, import and native-recorder failure coverage."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import wave
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from plaud_link import PlaudLink, LinkError, demo_wav

class FakeMic:
    available=True
    def start(self,path):self.path=path
    def stop(self):return demo_wav(.1)

class PlaudTest(unittest.TestCase):
    def test_synthetic_speech_fixture_and_verified_playback(self):
        fixture=self.root/'speech.wav'
        fixture.write_bytes(demo_wav(3))
        self.link=PlaudLink(self.root/'session',demo_audio=fixture)
        self.ready();self.op('capture',action='start')
        self.link.started-=1
        result=self.op('capture',action='stop')
        payload,kind=self.link.read_artifact(result['artifactId'])
        self.assertEqual(kind,'audio/wav')
        with wave.open(io.BytesIO(payload)) as wav:
            self.assertGreaterEqual(wav.getnframes(),16000)
            self.assertLess(wav.getnframes(),48000)
        artifact=self.link.data['artifacts'][result['artifactId']]
        (self.link.root/artifact['file']).write_bytes(b'changed')
        with self.assertRaisesRegex(LinkError,'verification failed'):
            self.link.read_artifact(result['artifactId'])
        with self.assertRaisesRegex(LinkError,'Unknown artifact'):
            self.link.read_artifact('../../private')

    def test_fixture_rejects_non_mono_wave(self):
        fixture=self.root/'stereo.wav'
        with wave.open(str(fixture),'wb') as wav:
            wav.setparams((2,2,16000,0,'NONE','not compressed'));wav.writeframes(b'\0'*400)
        with self.assertRaisesRegex(LinkError,'mono'):
            PlaudLink(self.root/'session',demo_audio=fixture)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.link=PlaudLink(self.root,FakeMic());self.i=0
    def tearDown(self):self.temp.cleanup()
    def op(self,kind,**payload):
        self.i+=1;return self.link.dispatch(kind,{'requestId':'request-%08d'%self.i,**payload})
    def ready(self):
        self.link.dispatch('enable',{'enabled':True});return self.op('session',title='Synthetic session')['sessionId']
    def test_disabled_default_does_not_create_files(self):
        self.assertFalse(self.link.snapshot()['enabled']);self.assertEqual(list(self.root.iterdir()),[])
        with self.assertRaisesRegex(LinkError,'Enable'):self.op('session',title='test')
    def test_idempotent_capture_and_request_conflict(self):
        self.ready();p={'requestId':'stable-123456','action':'start','sourceId':'plaud_fixture'}
        first=self.link.dispatch('capture',p);self.assertEqual(self.link.dispatch('capture',p),first)
        with self.assertRaises(LinkError):self.link.dispatch('capture',{**p,'action':'stop'})
        self.op('capture',action='highlight');self.assertEqual(len(self.link.snapshot()['capture']['highlights']),1)
        stopped=self.op('capture',action='stop');self.assertEqual(stopped['state'],'saved')
        a=self.link.snapshot()['artifacts'][stopped['artifactId']]
        with wave.open(io.BytesIO((self.root/a['file']).read_bytes())) as wav:self.assertEqual(wav.getframerate(),16000)
        again=PlaudLink(self.root);self.assertEqual(again.dispatch('capture',p),first)
    def test_active_source_and_disable_are_protected(self):
        self.ready();self.op('capture',action='start')
        for call in [lambda:self.op('capture',sourceId='mac_microphone',action='start',consent=True),lambda:self.link.dispatch('enable',{'enabled':False})]:
            with self.assertRaises(LinkError) as e:call()
            self.assertEqual(e.exception.code,'SOURCE_BUSY')
    def test_import_deduplicates_parts_preserves_versions_and_namespaces(self):
        sid=self.ready();p={'recordingId':'same-id','parts':{'transcript':'Original','summary':'Summary'}}
        first=self.op('import',**p);self.op('import',**p)
        self.assertEqual(len(self.link.snapshot()['artifacts']),2)
        self.op('import',**{**p,'parts':{'summary':'Revised'}})
        self.op('import',**{**p,'namespace':'different-export-owner'})
        self.assertEqual(len(self.link.snapshot()['artifacts']),5)
        export=self.link.export(sid).decode();self.assertIn('Original',export);self.assertIn('Revised',export)
        a=self.link.snapshot()['artifacts'][first['parts']['summary']];(self.root/a['file']).write_text('broken')
        with self.assertRaises(LinkError) as e:self.op('import',**p)
        self.assertEqual(e.exception.code,'RECOVERY_REQUIRED')
    def test_restart_interrupts_capture_without_claiming_saved(self):
        self.ready();self.op('capture',action='start');recovered=PlaudLink(self.root)
        self.assertEqual(recovered.snapshot()['capture']['state'],'interrupted');self.assertEqual(recovered.snapshot()['artifacts'],{})
    def test_mic_requires_consent_and_handles_failure(self):
        self.ready()
        with self.assertRaises(LinkError) as e:self.op('capture',sourceId='mac_microphone',action='start')
        self.assertEqual(e.exception.code,'MIC_PERMISSION_DENIED')
        self.op('capture',sourceId='mac_microphone',action='start',consent=True)
        def fail():raise LinkError('MIC_DISCONNECTED','disconnected')
        self.link.microphone.stop=fail
        with self.assertRaises(LinkError):self.op('capture',sourceId='mac_microphone',action='stop')
        self.assertEqual(self.link.snapshot()['capture']['state'],'failed');self.assertEqual(self.link.snapshot()['artifacts'],{})
    def test_cardputer_session_import_keeps_source_state_and_deduplicates(self):
        self.ready()
        text='POCKET_PLAUD_SESSION_V1\nSESSION_ID=P000001-100\nCLOCK=relative_monotonic_ms\nSTATE=closed\n\n200\tNOTE\tSynthetic note\n'
        self.op('cardputer_import',text=text);self.op('cardputer_import',text=text)
        self.assertEqual(len(self.link.snapshot()['artifacts']),1)
        self.assertEqual(next(iter(self.link.snapshot()['artifacts'].values()))['provider'],'cardputer_session_export')
        with self.assertRaises(LinkError):self.op('cardputer_import',text='unrelated text')
    def test_physical_control_and_malformed_import_rejected(self):
        self.ready()
        with self.assertRaises(LinkError):self.op('capture',sourceId='plaud_cloud',action='start')
        with self.assertRaises(LinkError):self.op('import',recordingId='x',parts={'summary':'valid','transcript':None})
        self.assertEqual(self.link.snapshot()['artifacts'],{})

if __name__=='__main__':unittest.main()
