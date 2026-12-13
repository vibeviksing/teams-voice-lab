# SIP lab (local)

A small PBX that plays the "border checkpoint" role so you can watch real SIP signalling. It is a stand-in for an SBC: same ideas (registration, routing, media), different product from the AudioCodes SBCs used in production.

**Status: scaffold. Not yet tested end to end.** Update this line once you have made a test call.

## Run it

```bash
docker compose up -d
docker compose logs -f asterisk
```

Everything binds to `127.0.0.1` only. Do not expose it to the internet.

## Make a test call

1. Install two softphones (for example Linphone on two devices, or one softphone plus a mobile app on the same Wi-Fi after changing the bind address to your LAN IP).
2. Register user `1001` and `1002` against `127.0.0.1:5060` using the passwords in `asterisk/pjsip.conf`.
3. From 1001, dial `6000` (echo test), then dial `1002`.

## Watch the signalling

```bash
docker compose exec asterisk asterisk -rx "pjsip set logger on"
docker compose logs -f asterisk
```

You should see `INVITE`, `100 Trying`, `180 Ringing`, `200 OK`, `ACK`, and finally `BYE`. Capture the same traffic in Wireshark (filter: `sip || rtp`) and save a screenshot to `docs/img/`.

## What to try next

- Block an extension in `extensions.conf` and watch the call fail with a 4xx response.
- Add a second "trunk" endpoint and a routing rule, which is the small-scale version of a voice route.
- Break the codec list on one side and watch the call fail with `488 Not Acceptable Here`.
