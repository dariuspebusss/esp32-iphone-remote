import asyncio
import os
import pty
import unittest
from unittest.mock import patch

from e32 import BUTTONS, Remote, connect, dimensions, keys, parse_status
from e32.serial import Simulator, Wire, choose


class Trace(Simulator):
    def __init__(self):
        super().__init__()
        self.log = []

    async def query(self, line):
        self.log.append(line)
        return await super().query(line)


class InputTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.wire = Trace()
        self.device = Remote(self.wire, "se")

    async def test_defaults(self):
        with patch("e32.Wire", side_effect=AssertionError):
            async with connect("xr") as phone:
                self.assertEqual(phone.point(207, 448), "5000 5000")

    async def test_tap(self):
        state = await self.device.tap(160, 284, double=True)
        self.assertEqual(state["sent"], 6)
        self.assertEqual(self.wire.log, ["s", "tap 5000 5000 65", "s", "tap 5000 5000 65", "s"])

    async def test_swipe(self):
        state = await self.device.swipe(160, 426, 160, 142, 300, 180)
        self.assertEqual(self.wire.last, "swipe 5000 7500 5000 2500 300 20 180")
        self.assertEqual(state["sent"], 23)
        await self.device.swipe(5, 5, 5, 550, 3000)
        self.assertTrue(self.wire.last.endswith("3000 180 0"))

    async def test_pinch(self):
        state = await self.device.pinch(160, 284, 32, 96)
        self.assertEqual(self.wire.last, "pinch 5000 5000 1000 3000 360 24")
        self.assertEqual(state["sent"], 27)

    async def test_validate_first(self):
        for task in (self.device.text("first🦋"), self.device.text("Hi\n"), self.device.text("a" * 501),
                     self.device.text(""), self.device.tap(320, 0), self.device.tap(False, 0),
                     self.device.tap(float("nan"), 14), self.device.tap(-1, 0), self.device.tap(1, 1, 2000),
                     self.device.pinch(20, 1, 12, 45), self.device.swipe(1, 1, 2, 2, pause=951),
                     self.device.key("unknown"), self.device.button("home\nlock")):
            with self.assertRaises(ValueError):
                await task
        self.assertEqual(self.wire.log, [])

    async def test_keys(self):
        self.assertEqual(set(keys.US), set(map(chr, range(32, 127))))
        await self.device.text("A@.")
        await self.device.key("v", 8)
        self.assertEqual([x for x in self.wire.log if x != "s"],
                         ["key 2 4 68", "key 2 31 68", "key 0 55 51", "key 8 25 68"])

    async def test_consumer(self):
        for name in BUTTONS:
            state = await self.device.button(name)
        self.assertEqual(state["sent"], 12)

    async def test_bad_status(self):
        raw = await self.wire.query("s")
        for token in ("protocol=2", "touch=1", "keyboard=1", "home=1", "map=400", "sent=0", "fail=0",
                      "conn=0", "enc=1", "orient=0", "mtu=185"):
            with self.assertRaises(RuntimeError):
                parse_status(raw.replace(token, ""))
        with self.assertRaises(RuntimeError):
            parse_status(raw.replace("185", "33"))

    async def test_uncertain_reply_stops(self):
        for error in (TimeoutError(), RuntimeError(), asyncio.CancelledError()):
            mock = Trace()
            device = Remote(mock, "se")
            with patch.object(mock, "query", side_effect=[await mock.query("s"), error]):
                with self.assertRaises(type(error)):
                    await device.tap(10, 10)
            with self.assertRaises(RuntimeError):
                await device.tap(10, 10)
            self.assertEqual(mock.sent, 0)

    async def test_counter_jump(self):
        await self.device.status()
        self.wire.sent += 1
        with self.assertRaises(RuntimeError):
            await self.device.button("home")
        self.assertTrue(self.device.blocked)
        self.assertEqual(self.wire.log, ["s", "s"])

    async def test_postcheck_failures(self):
        status = await self.wire.query("s")
        for reply, tail in [("[OK] swipe", status), ("[ERR] fail", status), ("[OK] tap", status),
                            ("[OK] tap", status.replace("sent=0", "sent=3").replace("fail=0", "fail=1")),
                            ("[OK] tap", status.replace("sent=0", "sent=3").replace("conn=0", "conn=1"))]:
            device = Remote(self.wire, "se")
            with patch.object(self.wire, "query", side_effect=[status, reply, tail]):
                with self.assertRaises(RuntimeError):
                    await device.tap(1, 1)
            self.assertTrue(device.blocked)

    def test_profile(self):
        self.assertEqual(dimensions("393x852"), (393, 852))
        for bad in ["phone", "568x320", "0x0", "320x568\n"]:
            with self.assertRaises(ValueError):
                dimensions(bad)

    def test_multiple_ports(self):
        with patch("e32.serial.ports", return_value=["a", "b"]):
            with self.assertRaises(ValueError):
                choose()
            self.assertEqual(choose("b"), "b")

    async def test_serial_pseudoterminal(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        with patch("e32.serial.choose", return_value=os.ttyname(slave)):
            transport = Wire()
        self.addCleanup(transport.close)
        os.set_blocking(master, False)
        remote = Remote(transport, "se")

        async def board():
            seen = []
            for _ in range(3):
                line = b""
                while not line.endswith(b"\n"):
                    try:
                        line += os.read(master, 2048)
                    except BlockingIOError:
                        await asyncio.sleep(.002)
                seen.append(line)
                reply = (await self.wire.query(line.decode().strip())).encode()
                os.write(master, b"[BLE] event\r\n" + reply[:4])
                await asyncio.sleep(.008)
                os.write(master, reply[4:] + b"\r\n")
            return seen

        status, seen = await asyncio.wait_for(asyncio.gather(remote.tap(160, 284), board()), 3)
        self.assertEqual(seen, [b"s\n", b"tap 5000 5000 65\n", b"s\n"])
        self.assertEqual(status["sent"], 3)
