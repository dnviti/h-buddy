# Fields used by the page

Detail of section 2 of `docs/protocol.md`. The fake server (`tools/fake_server.py`) answers exactly like this.
**A configuration field that is missing from the response is not shown:** the firmware exposes only what it can actually do.

## Common rules

- JSON in UTF-8. Writes carry the header `X-CSRF: <token>`, except `POST /api/login`.
- Error: the right HTTP code and `{"error":"code","message":"text for people"}`.
- Missing or expired session: `401`. Wrong anti-CSRF token: `403`. Too many attempts: `429` with `wait_s`.
- During setup (no password chosen yet) `status`, `config`, `networks` and `assistant/pair` answer without a login.

## Login

- `POST /api/login {password}` → `{csrf}`; wrong → `401 {error:"password",attempts_left:3}`; locked → `429 {wait_s:60}`.
- `GET /api/status` without a session → `401 {name}`: only used to write the name on the login page.

## `GET /api/status`

```json
{"name":"Kitchen","model":"H-Buddy S31","version":"1.0.0","state":"idle","error":null,
 "setup":false,"csrf":"…","uptime_s":7384,"time":1798578000,
 "network":{"connected":true,"ssid":"Home","ip":"192.168.1.60","rssi":-58,"mac":"AA:BB:CC:DD:EE:FF","hostname":"h-buddy-eeff","error":null},
 "assistant":{"connected":true,"paired":true,"latency_ms":38,"error":null},
 "mqtt":{"enabled":false,"connected":false,"error":null},
 "audio":{"volume":45,"muted":false,"microphones":[true,true,true,true],"realtime":0,"used":[true,true,true,true],"positions":[[-35,0],[35,0],[0,-35],[0,35]]},
 "memory":{"free":92160,"minimum":61440,"block":45056},"temperature_c":51.5,"cpu":[34,12],
 "restart":{"reason":"power_on","count":3},
 "update":{"on_trial":false,"rolled_back":false,"models":true},
 "music":{"state":"playing","title":"…","artist":"…","output":"speakers","ducked":false},
 "bluetooth":{"available":false,"connected":false,"name":null,"error":null,"latency_ms":null}}
```

- `state`: `boot setup offline idle listening thinking speaking muted error updating`.
- `csrf`: only with a valid session or during setup; needed after the page is reloaded.
- `time`: Unix seconds, `0` if the clock is not set yet. `cpu`: one entry per core, `null` if not measured.
- `network.error` goes back to `null` as soon as a new network is saved. Values: `null`, `"password"`, `"not_found"`, `"address"`. `assistant.error` and `mqtt.error`: short text or `null`.
- `restart.reason`: `power_on requested update watchdog brownout error factory_reset other`.
- `update.rolled_back`: the last firmware did not start properly and the previous one is back.
- `update.models`: the board also accepts voice models (S31 only). Missing or false: the page does not mention them.

- `music.state`: `stopped loading playing paused finished error`; the panel is shown only with `loading`, `playing` and `paused`. Without `music` it is never shown.
- `bluetooth.name`: the paired speaker, `null` if there is none, also when it is switched off. With `available:false` the page does not mention it.

## `GET/PATCH /api/config`

| Section | Fields |
|---|---|
| `general` | `name` |
| `network` | `ssid`, `password`*, `hostname`, `static_ip` (yes/no), `ip`, `netmask`, `gateway`, `dns` |
| `assistant` | `address` (`""`: not configured, as at first power-on: H-Buddy does not try to connect and `POST /api/assistant/pair` answers `409`) |
| `mqtt` | `enabled`, `address`, `port`, `user`, `password`*, `prefix` |
| `audio` | `volume`, `max_volume`, `music_during_dialogue` (0–100), `music_output` (`speakers`, `bluetooth`), `gain_db` (0–36), `sounds` (yes/no: sound at the start and end of listening), `interruptible` (yes/no, only if the board cancels echo: it can be called again while it answers), `mics_used` (number, from 2 to those fitted; only if it can be chosen), `mic_clock_reduced` (yes/no: remedy for long wires, only if the board provides it) |
| `wake_word` | `enabled`, `sensitivity` (0–100), `model`, `models` (read only: `[{"id":"…","name":"…"}]`) |
| `light` | `enabled`, `brightness`, `night`, `night_from` and `night_to` (`"22:30"`), `night_brightness` |
| `button` | `short` (`talk`, `stop`, `none`), `factory_reset` (yes/no: 10 seconds) |
| `access` | `password`*, `session_min` |

\* Read as `{"set":true}`, written as the new text (`""` removes it, only for Wi-Fi and MQTT). Changing `access.password`
also needs `access.current_password`, except during setup.

`PATCH` → `{"restart_required":false,"errors":{}}`. With errors: `400`, nothing is saved, keys are `section.field`
(`{"errors":{"mqtt.address":"Enter the server address."}}`).

**First setup:** a single `PATCH` with `general.name`, `network.ssid`, `network.password`, `access.password`. The board saves, tries
the Wi-Fi while keeping its access point on, and the page reads `network.connected`, `network.error` and `network.ip` from `/api/status`. The response to the
`PATCH` already opens the session (cookie) and carries `csrf`, so pairing can follow.

## The rest

- `GET /api/networks` → `{"in_progress":false,"networks":[{"ssid":"Home","rssi":-52,"secured":true}]}`. With `in_progress:true` the page asks again after 1.5 s.
- `POST /api/assistant/pair` → `{"code":"123456","expires_s":300}`. Done: `status.assistant.paired` becomes `true`. `DELETE /api/assistant/pair` unlinks.
- `POST /api/ask {text}` (max 500 characters) → `202 {}`; the answer arrives on the WebSocket.
- `POST /api/command`: `{"action":"volume","value":40}`, `{"action":"stop"}`, `{"action":"test_sound"}`, `{"action":"identify"}`,
  `{"action":"restart"}`, `{"action":"factory_reset","password":"…"}` (the page password, again).
  `{"action":"button"}` → `{"result":"listening|cancelled|stopped|muted|no_microphones|offline|busy"}`: like the physical button (section 8 of the protocol). The page uses it for “Talk”;
  for “Cancel” and “Stop” it sends `stop`, which does not reopen the microphones if the answer has just finished.
  `{"action":"mute","enabled":true}`: turns the microphones off or back on (section 10 of the protocol). Answers `{"muted":true}` with the real state;
  `503` with `message` if it failed: the page writes “off” only if the board confirms it.
  `{"action":"music_pause"}`, `{"action":"music_resume"}`, `{"action":"music_stop"}`.
- `GET /api/bluetooth` → `{"in_progress":true,"devices":[{"id":"…","name":"…","rssi":-55}]}`: like `/api/networks`, starts the search and the page asks again every 1.5 s.
  `POST /api/bluetooth {id}` → `202`; the outcome is read in `status.bluetooth` (`connected` or `error`, cleared at every attempt). `DELETE` forgets it and puts the output back on `speakers`.
- `POST /api/update`: binary body → `{}` then restart; wrong file → `400` with `message`.
- `POST /api/update/models`: as above, with `srmodels.bin`. There is only one copy: if the upload breaks off halfway, the page warns that voice may not work.
- `GET /api/log` → `{"lines":[{"s":12.3,"level":"I","module":"network","text":"…"}]}`, oldest first.
- `GET /api/diagnostics` → file with `Content-Disposition: attachment`.
- `POST /api/logout`: closes the session.

## `WS /api/live` (JSON text)

```json
{"type":"metrics","state":"listening","microphones":[true,true,true,true],"levels":[-41.5,-44.0,-39.2,-40.1],"direction":-18.0,"muted":false,"confidence":0.12}
{"type":"question_text","text":"…"}
{"type":"answer_text","text":"…"}
{"type":"error","code":"…","message":"…"}
```

`levels` in dB below full scale (−90…0). `direction` in degrees from −180 to 180: 0 front, positive to the right, ±180 behind; `null` if not reliable.

**Microphones.** `microphones`, `levels`, `used` and `positions` have one entry for each **fitted** microphone (2 to 4), in the same order; empty if the board's program does not use them.

- `muted` applies in every state. While muted the page does not look at `microphones`: with the clock stopped they may show as false.
- `microphones`: responding or not. `used`: needed for listening right now; if missing, all of them are.
- `positions`: millimetres from the centre, seen from above, like `geometry::MICROPHONES_MM`: x to the right of the person in front, y towards the back.
  From these the page derives names (“Front”, “Left”) and the drawing. Without positions: two microphones are “Left” and “Right”, more are “Microphone 1, 2…” and are not drawn.
- `realtime`: 0 fine, 1 at the limit, 2 the board cannot keep up. With 2 the page advises using fewer microphones.
- With fewer than three microphones in use the page only says which side the voice comes from: front and back get confused.

**Identity.** The Assistant page shows “H-Buddy” with `network.mac` in lower case, which is the `id` of section 7 of the protocol.

## How to include it

The build produces **a single file**: `generated/page.html.gz`. Serve it on `/` and, in the portal, for every unknown path, with the
headers from `generated/page.h` (type, encoding, CSP with the hashes of style and script, ETag). See `README.md`.
