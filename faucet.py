#!/usr/bin/env python3
"""Send the observed Oras faucet commands over Bluetooth LE."""

import argparse
import asyncio
import math
import sys

from bleak import BleakClient, BleakError


ADDRESS = "EA:A1:A8:0D:47:DB"
SERVICE_UUID = "2be32db1-5f6b-5bd8-8033-8d6dfb164900"
CHARACTERISTIC_UUID = "2be32db1-5f6b-5bd8-8a38-d6dfb1649000"
COMMANDS = {"open": b"\x62", "close": b"\x84"}


async def send_command(address: str, command: str, timeout: float) -> None:
    async with asyncio.timeout(timeout):
        async with BleakClient(address, timeout=timeout) as client:
            service = client.services.get_service(SERVICE_UUID)
            if service is None:
                raise BleakError(f"Faucet service {SERVICE_UUID} not found")
            characteristic = service.get_characteristic(CHARACTERISTIC_UUID)
            if characteristic is None or "write" not in characteristic.properties:
                raise BleakError("Writable faucet command characteristic not found")
            await client.write_gatt_char(characteristic, COMMANDS[command], response=True)
            print(f"{command.capitalize()} write acknowledged; check the faucet.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--address", default=ADDRESS, help="Faucet BLE address")
    parser.add_argument("--timeout", type=float, default=20, help="Overall timeout in seconds")
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be a positive finite number")

    try:
        asyncio.run(send_command(args.address, args.command, args.timeout))
    except (BleakError, OSError, TimeoutError) as error:
        print(f"Faucet command failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
