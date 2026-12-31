# TONFELD remote control

Pocket OS can control [TONFELD](https://github.com/markoblogo/TONFELD) over the local network. The integration is opt-in and uses TONFELD's stable cast API v1. The player was formerly named YTMamp.

## Configure TONFELD

For a source checkout, run this from `TONFELD/app` after its dependencies are
installed. Start the player with LAN access and a strong shared token:

```sh
INTEGRATION_HOST=0.0.0.0 INTEGRATION_TOKEN=choose-a-long-secret npm start
```

Start **Connections** on Cardputer and join its temporary `ABVX-Cardputer` Wi-Fi (with the displayed suffix on newer builds) from the computer. TONFELD remains loopback-only unless `INTEGRATION_HOST` is explicitly changed, and it refuses tokenless LAN mode. YouTube Music also needs another internet path on the computer, such as Ethernet, while Wi-Fi is attached to Cardputer.

## Configure Pocket OS

Set **CAST HOST** to the computer's address on the Cardputer network (normally `192.168.4.2`) and **CAST PORT** to `18880` in Settings. Put the same token in `/CARDPTR/CONFIG.TXT` on the SD card:

```text
CAST_TOKEN=choose-a-long-secret
```

Pocket OS never shows the token on screen. The configuration file stores it as plain text on the SD card, so keep that card private. Saving Settings preserves the token.

## Controls and current evidence

Pocket OS uses `GET /api/cast/status` and sends `toggle`, `next`, and `prev` to `POST /api/cast/cmd`. The request format, token header, API version, fallback behavior, and firmware compilation are covered by automated checks. Real Cardputer-to-TONFELD LAN control still needs a physical-device entry in [HARDWARE_ACCEPTANCE.md](HARDWARE_ACCEPTANCE.md).

## Compatibility names

The contract verified against TONFELD main commit `78972fec486f828ba94b4cd82abcd985aa79cfed` is byte-identical to `integrations/ytmamp-v1.json`. The legacy file name, `X-YTMAMP-Token`, `X-YTMAMP-API-Version` and `x-ytmamp-api-version` are wire-compatibility identifiers, not the current product name. Historical rc2/rc3 notes retain their original naming.

Upstream: [integration API](https://github.com/markoblogo/TONFELD/blob/main/docs/integration-api.md) and [Cardputer contract](https://github.com/markoblogo/TONFELD/blob/main/docs/cardputer-contract.v1.json).
