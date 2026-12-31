from pathlib import Path
import socket
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import wifi_sync as ws


class Discovery(unittest.TestCase):
    def test_last_known_address_still_needs_verification(self):
        record = dict(ip='192.168.10.8',cert='a'*64,token='b'*64)
        with patch.object(ws,'saved_pair',return_value=record), patch.object(socket,'socket') as sock:
            sock.return_value.__enter__.return_value.recvfrom.side_effect=socket.timeout
            self.assertEqual(ws.discover(),[dict(ip=record['ip'],cert='a'*12,known=True,cached=True)])
            record['ip']='1.1.1.1'
            self.assertEqual(ws.discover(),[])

    def test_only_current_local_replies(self):
        with patch.object(ws, 'saved_pair', return_value=dict(cert='b'*64,token='c'*64)), \
                patch.object(ws.secrets,'token_hex',return_value='a'*16), \
                patch.object(socket,'socket') as sock:
            channel=sock.return_value.__enter__.return_value
            msg=b'POCKET-ADV '+b'a'*16
            addr=('192.168.10.8',43821)
            valid=msg+b' '+b'b'*64
            channel.recvfrom.side_effect=[
                (msg+b' '+b'd'*64,('10.0.0.4',43821)), (valid,('8.8.8.8',43821)),
                (valid,('10.0.0.5',80)), (b'old '+valid,('10.0.0.6',43821)),
                (valid,addr),socket.timeout(),(valid,addr),socket.timeout()]
            self.assertEqual(ws.discover(),[dict(ip=addr[0],known=True,cert='b'*12),
                                            dict(ip='10.0.0.4',known=False,cert='d'*12)])
            channel.sendto.assert_called_with(msg,('255.255.255.255',43821))


if __name__=='__main__':
    unittest.main()
