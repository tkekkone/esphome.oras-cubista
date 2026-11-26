import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import faucet


class FaucetCommandTests(unittest.IsolatedAsyncioTestCase):
    async def test_open_and_close_write_with_response(self):
        characteristic = MagicMock(properties=["write"])
        service = MagicMock()
        service.get_characteristic.return_value = characteristic
        client = MagicMock()
        client.services.get_service.return_value = service
        client.write_gatt_char = AsyncMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=False)

        with patch.object(faucet, "BleakClient", return_value=client):
            await faucet.send_command(faucet.ADDRESS, "open", 2)
            await faucet.send_command(faucet.ADDRESS, "close", 2)

        self.assertEqual(
            client.write_gatt_char.await_args_list,
            [
                unittest.mock.call(characteristic, b"\x62", response=True),
                unittest.mock.call(characteristic, b"\x84", response=True),
            ],
        )

    async def test_missing_service_does_not_write(self):
        client = MagicMock()
        client.services.get_service.return_value = None
        client.write_gatt_char = AsyncMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=False)

        with patch.object(faucet, "BleakClient", return_value=client):
            with self.assertRaises(faucet.BleakError):
                await faucet.send_command(faucet.ADDRESS, "open", 2)

        client.write_gatt_char.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
