"""Provision one user-selected AirPort network on the attached ADV via USB."""
import argparse
import getpass
import re
import subprocess
import sys
import time


def frame(token, ssid, password):
    if not re.fullmatch(b'[0-9a-f]{8}', token):
        raise ValueError
    for value, minimum, limit in ((ssid, 1, 32), (password, 8, 63)):
        if not minimum <= len(value) <= limit or any(c < 32 or c > 126 for c in value):
            raise ValueError
    return token + b':' + ssid.hex().encode() + b':' + password.hex().encode() + b'\n'


def keychain(name):
    result = subprocess.run(['/usr/bin/security', 'find-generic-password',
                             '-D', 'AirPort network password', '-a', name, '-w'],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=70)
    if result.returncode:
        raise RuntimeError('No matching Wi-Fi password or access declined. Use --prompt.')
    return result.stdout.removesuffix(b'\n')


def main():
    import serial
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('port')
    parser.add_argument('ssid')
    parser.add_argument('--prompt', action='store_true', help='Type privately instead of using Keychain')
    args = parser.parse_args()
    if not re.fullmatch('/dev/cu.usbmodem[A-Za-z0-9]+', args.port):
        raise ValueError
    ssid = args.ssid.encode()
    frame(b'00000000', ssid, b'12345678')
    with serial.Serial(args.port, 115200, timeout=0.4, write_timeout=3, exclusive=True) as dev:
        dev.reset_input_buffer()
        print('Open Transfer > U on the connected ADV now.', flush=True)
        end = time.monotonic() + 150
        while time.monotonic() < end:
            match = re.fullmatch(rb'ADV-HOME-1 ([a-f0-9]{8})', dev.readline(256).strip())
            if not match:
                continue
            if args.prompt and not sys.stdin.isatty():
                raise RuntimeError('Use an interactive terminal for --prompt.')
            secret = getpass.getpass('Wi-Fi password: ').encode() if args.prompt else keychain(args.ssid)
            packet = frame(match[1], ssid, secret)
            del secret
            dev.reset_input_buffer()
            for _ in range(8):
                if dev.readline(256).strip() == match[0]:
                    break
            else:
                raise RuntimeError('USB setup expired. No password sent.')
            dev.write(packet)
            del packet
            for _ in range(15):
                if dev.readline(256).strip() == b'ADV-HOME-REVIEW':
                    print('Check the name on ADV and press Enter to join or Go to cancel.')
                    return
            raise RuntimeError('No acknowledgement. Check ADV.')
        raise RuntimeError('No USB setup signal. No password sent.')


if __name__ == '__main__':
    try:
        main()
    except ValueError:
        sys.exit('Invalid USB port, network name or passphrase format.')
    except RuntimeError as err:
        sys.exit(str(err))
    except (OSError, subprocess.SubprocessError):
        sys.exit('USB or Keychain unavailable.')
