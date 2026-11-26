# Oras faucet BLE test

The captured app commands write `62` (open) or `84` (close) to a BLE
characteristic. The program sends one command per invocation and disconnects.
An acknowledged write is not proof that the water actually changed state.
See [BLUETOOTH.md](./BLUETOOTH.md) for the full protocol findings.

Install Python 3.11 or newer and the dependency. On Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python faucet.py open
.venv/bin/python faucet.py close
```

On Windows, run these commands in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python faucet.py open
.\.venv\Scripts\python faucet.py close
```

The default address is the faucet observed during capture. Use
`--address XX:XX:XX:XX:XX:XX` for a different address and `--timeout` to
change the overall timeout. Disconnect the Oras app first; a
faucet may allow only one BLE connection at a time.

Supervise the faucet and keep the drain clear during testing.

This requires a working Bluetooth LE **controller**, not just a sniffer.
On Linux, Bleak requires BlueZ and its D-Bus service; on Windows, run the
script using Windows Python and a working Windows BLE adapter. Bluetooth
hardware attached to Windows is not automatically available inside WSL.
The Nordic dongle was running BLE sniffer firmware and cannot be assumed to
work as a normal controller without changing its firmware. This tool does not
reflash it. The Python program has not yet been tested against the faucet.

Test close as well as open before relying on automation. A lost connection,
failed command, or device timeout can leave the actual water state unknown.

## ESPHome

`oras-esphome.yaml` is an ESPHome package exposing separate Open and Close
buttons to Home Assistant. Copy it alongside an existing ESPHome configuration
and add:

```yaml
packages:
  oras_faucet: !include oras-esphome.yaml
```

The equivalent configuration was compiled, installed on an ESP32, and tested
successfully with this faucet for both open and close.
It sets BLE scanning to non-continuous for on-demand connections; review that
setting before combining it with other BLE components. The faucet uses a random
BLE address, which the ESPHome client sets before connecting. Connections can
take several seconds or time out. Repeated Open presses while Open is in
progress are ignored; a different command can still replace a pending command.
An Open press after the previous operation finishes starts a new operation.
It does not report the actual faucet state, and an acknowledged write does not
guarantee water flow. Do not rely on it as a safety shutoff.

### Optional keep-connected package

As an alternative to the on-demand package, use
`oras-esphome-keep-connected.yaml` (include only one of the two packages).
The **Faucet Keep Connected** switch controls the desired connection mode:

- On: connect and retry after connection failures or disconnections.
- Off: disconnect; Open and Close still connect on demand and disconnect
  afterward. If a command is in progress when switched off, it finishes first.

The switch starts off after an ESP32 restart. **Faucet BLE Connected** reports
the current BLE connection, not the water state or the requested switch mode.
While a connection is being established, Open and Close wait up to 30 seconds;
a timeout is logged as an error. This package experimentally sets the BLE
connection-attempt timeout to 10 seconds (the ESPHome minimum), instead of the
20-second default, and retries when the client becomes idle. The 30-second
command limit is separate and includes connection and service discovery.
Repeated Open presses during an active Open are ignored, and a different command
can replace a pending one.

This alternative was installed on the ESP32 and the user confirmed that Open
and Close worked quickly while connected. Connection retries have not been
independently verified. Keeping the connection open could affect faucet
battery life or access from the phone app; neither effect has been measured.
Connections and writes can still fail, so supervise the faucet and do not rely
on the controls as a safety shutoff.

The keep-connected package also reads the battery and five statistics
characteristics once after connecting. It exposes battery percentage and
voltage, open-count, consumption, and elapsed-time sensors. Some usage-field
meanings and scaling are inferred from live reads and app values; the sensor
names do not mark those uncertainties. Values are snapshots taken at
connection and refresh after the next connection, not periodic readings.
Automatic-flush counters are omitted because their fields have not been
identified. See
[BLUETOOTH.md](./BLUETOOTH.md) for the evidence and caveats.
