# ADV wireless and speech preview

This local build uses the 8 MiB ADV OTA layout and Companion's private media
profile. The original rc6 image and the legacy partition table do not support
wireless firmware installation.

## Transfer

- **HOME** — Leave the Mac on its usual network. On ADV, choose Transfer,
  press H to scan for compatible 2.4 GHz networks. The large-label
  build shows three names per screen and scrolls the selected long name.
  The emulator shows a labelled read-only demo with synthetic names. Select with Up/Down,
  press Enter, type the password and press Enter to join. R rescans.
  M permits manual SSID entry for hidden networks. Use Shift for capitals
  and symbols. Use a WPA2-compatible network with an ASCII name (1–32 bytes)
  and passphrase (8–63 bytes). Devices must be able to reach each other.
- One local profile is saved after an IP is assigned. H lists it first
  with a star, even when out of range. Enter rejoins it. E changes the
  password. F then Enter forgets the profile. A failed join leaves the
  last working profile intact. Go stops a retry. DIRECT is independent.
- For a long password, use a trusted USB cable and a confirmed build.
  On macOS with pyserial, run
  `python3 tools/home_usb.py /dev/cu.usbmodem1101 "Your SSID"` with the
  actual port and network. Opening the port may reboot ADV. Once it
  boots, press U in Transfer within two minutes. Authorize the specific
  AirPort item if prompted, or use the helper's --prompt flag for hidden
  terminal input. Check the name on ADV before Enter. Go cancels.
  The USB frame is plaintext over the cable. Never capture the serial traffic.
- On the Mac choose Wi-Fi → HOME. Companion looks for open Transfer
  sessions on the local network. If needed, allow local network access
  and use ↻. Choose the matching device, compare all 12 ID digits with
  the physical screen, tick the match box, enter the current eight-digit
  PIN and leave **Remember** selected. Choose **Preview**. Only pair
  on a trusted network. After six PIN failures restart Transfer.
- Next time, open Transfer → H → Enter on the starred network. Open Wi-Fi
  in Companion and choose **Preview** for the saved ADV. Its address can
  change. Preview authenticates the device and reads inventory. No transfer
  or firmware installation starts automatically.
- If discovery is blocked, Preview can verify the last paired IP. If it
  has changed, select Manual and enter IPv4, ID and PIN.
  For firmware predating discovery, leave Remember unchecked and use
  the existing manual flow for the first OTA upgrade.
- Forget in Companion removes the local link. On ADV, Transfer → H →
  P → Enter revokes all paired Macs while keeping the network. F → Enter
  on the starred network forgets both Wi-Fi and pairing.
- **DIRECT** — On ADV choose Transfer → Enter. Manually join the displayed
  WPA2 network on Mac. Choose DIRECT → Preview. The access point is local
  only. Switching the Mac to it may interrupt internet access. This mode
  uses HTTP inside the temporary WPA2 network.
- Both modes use the same reviewed TXT, Voice backup and clock operations.
  Reconnect and preview again after an interruption. Go stops Transfer.
  Use [Books](COMPANION_DESKTOP.md#wireless-books) for selected titles. Music and video still require a reader.

If Discovery finds the saved device but TLS resets, Companion retries
opening the connection once before sending any HTTP request. This retry
never replays an upload. If both attempts fail, stop Transfer, restart
the ADV with BtnRst when idle and rejoin HOME. Keep the saved link.
Never reset during firmware staging or trial confirmation.

## Trust and storage

UDP 43821 broadcasts carry a random request ID. Replies echo it with the
public certificate fingerprint. Discovery results are untrusted hints.
The first HTTPS connection checks the displayed fingerprint prefix before
sending the PIN. Later connections check the full saved SHA-256 digest
before sending the link token. A fresh PIN is generated every session.
The token and private key never appear in discovery packets. Direct mode
does not offer pairing.

One Mac profile is stored in the user's Companion support directory as
`home-pair.json` (mode 0600). Pairing another device replaces that profile.
The ADV stores the network and TLS identity in unencrypted NVS.
Protect full-flash backups and Mac account access. Forgetting a profile
does not securely erase old flash pages or backups. Avoid screenshots of
pairing details.

## Wi-Fi update

1. Under Firmware choose Build pair or an existing OTA1 pair. Test its
   emulator image, try the relevant keys and select Test passed.
2. On the hardware start Transfer. In Companion select the matching mode,
   Preview, check the device and choose Wi-Fi update. Check the selected
   ADV digest. Keep power connected. Companion backs up internal Voice
   before sending the physical image.
3. Wait for staging to finish. Match the first 12 SHA-256 digits on ADV
   and Mac. Press Enter only on a match. Go cancels. An unaccepted staged
   image expires after 90 seconds. No boot change happens on upload alone.
4. After reboot, press Enter on UPDATE CHECK within 90 seconds to keep
   the new slot. Go, reset or timeout before confirmation triggers rollback.
   Avoid opening a serial monitor during trial boot because USB can reset
   the board. If the screen is unreadable, let the trial expire.

Images are local builds. Hash checks and manual approval do not establish
publisher signatures. Only install trusted builds on a trusted network.
The main loop writes the inactive slot. The running image, partition table,
bootloader and Voice are outside the OTA write range. A legacy USB updater
cannot safely select an OTA slot. Never use a generic flash command on a
migrated device. It can overwrite the layout and boot selection.

## English speech

- In Pocket AI, completed replies speak by default. Tab toggles speech and
  saves the preference. The input shows the tail in double-size type.
- In an open English book or note, press V to start or stop. Reader underlines
  the current word and advances pages. Global mute and active audio take
  precedence. Go leaves the view.
- The [on-device synthesizer](../main/speech/README.md) runs without network
  access. Expect a synthetic voice. QEMU simulates playback timing using
  generated PCM. Test audible playback on hardware.

## Build boundaries

Companion Build pair prepares an isolated SDK configuration with
`partitions_ota.csv`, bootloader rollback and the HTTPS server enabled.
Both profiles use POCKET_WIRELESS and POCKET_USTM. Only the emulator uses
POCKET_EMULATOR_MEDIA. The application version prefix distinguishes ADV-OTA1
from EMU-OTA1. Each app slot has 2 MiB. The two OTA metadata sectors start
at 0xe000. Voice stays at 0x410000. Initial migration requires a verified full
flash backup, a known working slot 0 image under 2 MiB, the rollback-capable
bootloader and preservation of NVS and Voice. This is separate from routine
Wi-Fi updates.
