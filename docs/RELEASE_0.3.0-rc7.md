# Pocket OS 0.3.0-rc7 · pre-release

For M5Stack Cardputer ADV. Physical acceptance of this build is still open.

## Wireless books

Place files in `~/Downloads/Cardputer Local/Books Source`. Open Transfer on
the device. Choose **Wi-Fi → DIRECT or HOME → Books → Preview** in Companion.
Select the titles you want and press **Sync selected**. Existing matching
text can receive a title and author without a second copy. If interrupted,
preview again. The Companion and firmware must both support wireless books.

The new transport uses 4 KiB book chunks and connection reuse on HOME.
Verification reads back at most 4 KiB per main-loop iteration.
Loopback HTTPS tests covered duplicate files and an interrupted index write.
A previous manual HOME transfer worked on hardware, including speech and
speed reading. End-to-end RC7 throughput is still unmeasured.

## Choose the correct profile

- The USB binaries in this kit target the original single-slot **factory**
  layout on ADV. Back up Voice and verify the layout before installation.
  English speech is available with V in Reader and Notes. Transfer uses DIRECT.
- **Already using HOME or OTA1? Do not flash these USB files.** Use the
  separate private dual-slot build through Companion. It adds remembered HOME,
  device pairing, app updates over Wi-Fi and Pocket AI with optional speech.
  Never install the emulator image on a physical board.
- Companion ships as source with a local Mac installer. It includes note
  preview, Voice backup, clock sync and local firmware management. The optional
  emulator assets require a separate runtime. No ROM, private media or
  configured device is supplied. Continue to use the SD reader for libraries.

Run `shasum -a 256 -c SHA256SUMS.txt` in the assembled kit before use.

## Audit and verification

- The factory packager checks the build profile, flash manifest and partition
  digest. A private OTA build failed the factory packaging test as intended.
  The kit now includes keyboard and speech notices and wireless setup files.
- Local host checks and JavaScript syntax checks passed. The two archives
  passed integrity checks. An isolated Companion install passed local code
  signature verification. This does not establish Apple notarization.
- ESP-IDF 5.4.2 compiled the factory, private ADV and virtual media images.
  The factory app stays within the 1.75 MiB growth budget. The private app
  fits its 2 MiB slot. Keep size checks on both profiles. Extract Transfer handling
  incrementally from main.cpp, preserving main-loop ownership of writes.
- On the virtual board, Launcher, Reader, speed reading and return passed.
  A separate one-book image exercised Reader without an index entry.
- Remaining risks include the single saved HOME profile, credentials in
  unencrypted device storage, intermittent connection resets, interrupt
  recovery and a separate physical DIRECT test. Check GitHub Actions for CI results. No physical
  RC7 installation was performed for this package.

In the repository see docs/INSTALL.md, docs/WIRELESS_ADV.md and
docs/HARDWARE_ACCEPTANCE.md for layout, recovery and physical evidence.
