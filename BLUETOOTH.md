# Oras faucet Bluetooth findings

Investigation date: 18 November 2026. These findings apply to the tested
Oras Cubista/Electra faucet, identified by the user as product 2816FZ. Other
models or firmware versions may behave differently.

## Device and GATT endpoint

| Item | Observed value |
| --- | --- |
| Transport | Bluetooth Low Energy (BLE) |
| Faucet address | `EA:A1:A8:0D:47:DB` |
| Address type | Random (`0x01`), as reported in successful Android connection events |
| Primary service UUID | `2be32db1-5f6b-5bd8-8033-8d6dfb164900` |
| Command characteristic UUID | `2be32db1-5f6b-5bd8-8a38-d6dfb1649000` |
| Service handle range in capture | `0x0025` through `0x0041` |
| Characteristic declaration handle in capture | `0x002c` |
| Characteristic value handle in capture | `0x002d` |
| Characteristic properties in capture | `0x08`: write; not read, notify, indicate, or write without response |

Use the UUIDs for discovery rather than assuming the captured handles are
stable across devices or firmware. The observed address is specific to this
faucet; random address type alone does not establish whether the address will
remain stable indefinitely.

## Commands

Connect as a BLE central, discover the service and characteristic, then send
one byte using an **ATT Write Request** (write with response):

| Action | Value |
| --- | --- |
| Open | `62` hex |
| Close | `84` hex |

The Android app sent opcode `0x12` (Write Request) to value handle `0x002d`.
In the repeated capture the sequence was `62`, `62`, `84`, `62`, `84`; each
request received a Write Response. An earlier capture also contained an open
and close write with the same values. The user confirmed water flow during
the app test.

The app's repeated open write is an observation, not a requirement: a
single write per button action was sufficient in the ESP32 test. No checksum
or additional bytes were observed in these command values. The meaning of
other commands has not been established.

An ATT write response acknowledges the GATT operation; it does not by itself
prove that water started or stopped.

## Possible usage statistics

At connection, the Android app actively read several characteristics before
sending any open or close commands. Comparing the raw values with the user's
screenshots gives several strong candidate mappings. The captures and
screenshots were taken at different times, so small counter differences are
expected; field meaning and scaling are still inferred rather than confirmed.

The readable characteristics below belong to service
`2be32db1-5f6b-4cbd-8803-38d6dfb16490`. Handles are from these captures;
use UUIDs for discovery.

The first parser draft assigned each field to the preceding UUID. Live ESPHome
reads corrected the mapping; the firmware now reads these UUIDs:

| Value handle in the original capture | Corrected characteristic UUID | Observed data |
| --- | --- | --- |
| `0x0018` | `2be32db1-5f6b-4cbd-8843-8d6dfb164900` | Battery statistics, 16 bytes |
| `0x001a` | `2be32db1-5f6b-4cbd-8853-8d6dfb164900` | Time statistics, 20 bytes |
| `0x001c` | `2be32db1-5f6b-4cbd-8863-8d6dfb164900` | Open count and fine consumption, 20 bytes |
| `0x001e` | `2be32db1-5f6b-4cbd-8873-8d6dfb164900` | Consumption and trip open count, 20 bytes |
| `0x0020` | `2be32db1-5f6b-4cbd-8883-8d6dfb164900` | Trip consumption and counter-reset time, 12 bytes |

Live reads and Home Assistant values support these field interpretations:

| Characteristic UUID suffix | Offset and interpretation |
| --- | --- |
| `8843` | Offset 4: little-endian `uint16`, hundredths of a volt; offset 6: battery percentage |
| `8853` | Offset 4: little-endian `uint16`, seconds since last open; offset 12: little-endian `uint32`, seconds from reset |
| `8863` | Offset 0: little-endian `uint32`, open count; offset 8: little-endian `uint32`, fine consumption divided by 100 for litres |
| `8873` | Offset 0: little-endian `uint32`, consumption in litres; offset 4: little-endian `uint32`, trip open count |
| `8883` | Offset 4: little-endian `uint32`, trip consumption in litres; offset 8: little-endian `uint32`, seconds from counter reset |

The corrected live readings correlated with the dashboard (about 6.05 V,
100% battery, 48,016 opens, and 24,991 L consumption). The time-since-last-open
value is exposed as seconds; for example, 1,380 seconds is 23 minutes. Earlier
app and capture readings were taken at different times, so their elapsed-time
values need not match. These values were verified against live reads, but the
underlying field meanings and consumption scaling remain inferred from
correlation rather than a vendor protocol specification.

Two other values correlate closely with the time statistics:

| Screenshot field | Displayed value | Candidate BLE value | Interpretation |
| --- | --- | --- | --- |
| Time from last reset | 306 d 3 h | UUID `8853`, offset 12: 26,434,800 s and 26,438,400 s | 305 d 23 h and 306 d 0 h; plausible elapsed seconds |
| Time from last counter reset | 1503 d 6 h | UUID `8883`, offset 8: 129,869,580 s and 129,870,000 s | 1503 d 2 h 53 min and 1503 d 3 h; plausible elapsed seconds |
| Time from last open | 1 h 55 min | UUID `8853`, offset 4: 7,440 s and 7,860 s | 2 h 4 min and 2 h 11 min; possible timer, but does not match this later screenshot |

The mismatch in times can result from captures and screenshots being taken at
different times or an intervening open/reset. These fields are plausible
seconds-based timers, not confirmed mappings.

In the 12-byte read at UUID `8883`, the four-byte value at offset 4 is also
24,982 in both captures, consistent with another whole-litre consumption
field. The four-byte value at offset 8 is 129,869,580/129,870,000 seconds and
plausibly represents elapsed time from counter reset.

Both automatic-flush counters in the screenshot are zero. The variable-length
reads have not yet been mapped confidently to these counts.

The keep-connected ESPHome package reads each of these five characteristics
once after service discovery and parses the fields above. Its Home Assistant
sensor names omit “candidate”; some meanings and scaling remain inferred as
described above. These are connection-time snapshots: they are not polled
again until the next BLE connection. Automatic-flush counters are not exposed
because their fields have not been identified.

These are correlations, not a decoded protocol. Confirm them by taking a new
capture while noting app values and timestamps, then make one controlled faucet
operation or measure a known quantity and compare again before treating
consumption values as calibrated.

## Authentication and security

The user stated that open and close do not require authentication, unlike some
settings. The independently implemented ESP32 controls worked without
entering a settings password or performing an application-level login. This
does not establish the authentication, pairing, bonding, or encryption
requirements of other operations, devices, or firmware versions. The settings
protocol was not reverse engineered.

Treat BLE captures as sensitive: Android HCI logs can contain unrelated
Bluetooth traffic and device identifiers.

## ESP32 / ESPHome test

The implementation in [oras-esphome.yaml](./oras-esphome.yaml) connects on
demand, writes the selected byte with response, and disconnects. The equivalent
configuration was compiled with ESPHome 2026.10.2, installed over the network
on the user's ESP32, and tested with the Oras app closed. The user confirmed
that both Open and Close operated the faucet.

For ESPHome 2026.10.2, the direct connection with `auto_connect: false`
initially used the default public address type and failed. Setting the random
address type immediately before connecting fixed that mismatch:

```yaml
- lambda: id(oras_faucet).set_remote_addr_type(BLE_ADDR_TYPE_RANDOM);
- ble_client.connect: oras_faucet
```

The corrected ESP32 logs showed `0x01 Connecting`, successful connection,
service discovery, the expected characteristic, and write type
`ESP_GATT_WRITE_TYPE_RSP`. Physical operation was confirmed by the user, not
inferred from the log.

Connections were not instant or completely reliable. One corrected-address
attempt timed out after about 20 seconds with status `133`; another connected
after several seconds. In the successful test, connection plus service
discovery took roughly 5 and 6 seconds for the two operations. These are
observations, not guaranteed limits. Keep the phone app disconnected when
testing; whether the faucet permits multiple simultaneous clients was not
established.

The script uses `mode: restart`: a different command replaces a pending
command. In one test, Close was pressed while Open was still connecting and
replaced the pending Open. The current package ignores repeated Open presses
while Open is in progress; once that operation ends, another Open starts a new
operation. The updated ESP32 was tested with two quick Open presses: its log
showed the duplicate being ignored, and the user confirmed that Open and
subsequent Close worked. Separate attempts still encountered connection
timeouts.
An earlier queued implementation accumulated stale commands. The buttons do
not report the physical water state and are not a safety shutoff. Supervise
testing, keep the drain clear, and use the normal shutoff if necessary.

The ESP32 build also warned that its old bootloader lacks OTA rollback; the
OTA update nevertheless succeeded. Updating the bootloader requires a
one-time USB flash.

The alternative [keep-connected package](./oras-esphome-keep-connected.yaml)
was subsequently installed on the ESP32. The user confirmed that Open and
Close were fast while connected, and that a motion automation could trigger
connection in advance. Logs also showed the connection indicator turning on
and the ESP32 disconnecting when the keep-connected switch was turned off.
One subsequent successful connection took about 8.5 seconds before service
discovery. The package's experimental 10-second connection timeout and retry
behavior need further testing; battery impact and phone app coexistence remain
unknown.

## PC and capture limitations

[faucet.py](./faucet.py) implements the same UUIDs and one-byte writes using
Bleak, with write response enabled. Its mocked tests passed, but it has not
been tested against the faucet. It requires a working BLE central/controller.
The Nordic dongle was running sniffer firmware, which is not a normal BLE
controller; it was not reflashed. No BLE controller was exposed to the WSL2
environment during testing. See [README.md](./README.md) for running the tool.

The Nordic sniffer did not yield usable GATT traffic in the initial attempt.
The protocol evidence instead came from Android Bluetooth HCI logs extracted
from two authorized bug reports. Full bug reports were removed and HCI logging
was disabled afterward; the extracted captures remain in session-local
storage and may contain unrelated traffic.

## Remaining unknowns

- Whether the faucet's random address changes, and how other units identify
  themselves.
- The protocol for settings, status, usage-statistics fields and units, other
  characteristics, and error states.
- Whether a command is automatically reversed after a timeout, or what happens
  to the water state following a failed connection or power loss.
- Whether a physical BLE button can act as a central and issue these writes
  directly. The tested implementation uses Home Assistant buttons through an
  ESP32; a physical button has not yet been configured.
