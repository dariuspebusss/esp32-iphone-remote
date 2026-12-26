from contextlib import asynccontextmanager
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch
import time
import unittest

from PIL import Image

from e32.gui import location
from e32.screen import AirPlay, USB, decode, fit, frames, usb


class ScreenTests(unittest.IsolatedAsyncioTestCase):
    def test_scale(self):
        self.assertEqual(location(103, 224, 206, 448, (414, 896)), (207, 448))
        for x, y in ((-1, 0), (0, -1), (206, 0), (0, 448)):
            self.assertIsNone(location(x, y, 206, 448, (414, 896)))

    def test_match(self):
        image = Image.new("RGB", (828, 1792), "white")
        self.assertIs(fit(image, "xr"), image)
        with self.assertRaises(ValueError):
            fit(image, "se")

    def test_crop(self):
        image = Image.new("RGB", (800, 568))
        image.paste("red", (240, 0, 560, 568))
        cropped = fit(image, "se", air=True)
        self.assertEqual(cropped.size, (320, 568))
        image.putpixel((0, 0), (255, 0, 0))
        with self.assertRaises(ValueError):
            fit(image, "se", air=True)

    def test_y4m(self):
        data = b"YUV4MPEG2 W320 H568 F60:1 Ip A1:1 C420jpeg\nFRAME\n" + bytes([128]) * (320*568*3//2)
        packet, = frames(BytesIO(data))
        self.assertEqual(decode(packet, "se").size, (320, 568))
        with self.assertRaises(EOFError):
            list(frames(BytesIO(data[:-1])))

    def test_reject_bad_stream(self):
        for line in (b"FRAME\n", b"YUV4MPEG2 W9999 H1080 C420\n", b"YUV4MPEG2 W320 H568 C444\n"):
            with self.assertRaises(ValueError):
                list(frames(BytesIO(line)))

    def test_stale(self):
        air = AirPlay("se")
        air.proc = MagicMock()
        air.proc.poll.return_value = None
        air.latest = time.monotonic() - 3, 320, 568, b""
        self.assertIsNone(air.poll())
        air.ended = True
        with self.assertRaises(RuntimeError):
            air.poll()

    async def test_usb(self):
        data = BytesIO()
        Image.new("RGB", (640, 1136)).save(data, format="PNG")
        service = AsyncMock()
        service.get_screenshot.return_value = data.getvalue()
        self.assertEqual((await USB(service, "se").frame()).size, (640, 1136))

    async def test_ambiguous_usb(self):
        from pymobiledevice3.usbmux import MuxDevice
        devices = [MuxDevice(n, f"fake-{n}", "USB") for n in range(2)]
        with patch("pymobiledevice3.usbmux.list_devices", return_value=devices):
            with self.assertRaises(RuntimeError):
                async with usb("se"):
                    self.fail("Identified multiple devices as one")

    async def test_transport(self):
        from pymobiledevice3.usbmux import MuxDevice

        @asynccontextmanager
        async def service(*args, **kwargs):
            yield MagicMock()

        for version in ("15.8.8", "18.4.1"):
            lock = MagicMock()
            lock.udid = "test"
            lock.product_type = "iPhone8,4"
            lock.product_version = version
            lock.paired = True
            lock.__aenter__.return_value = lock
            tunnel = MagicMock()
            tunnel.__aenter__.return_value.udid = "test"
            sb = MagicMock()
            sb.__aenter__.return_value.get_homescreen_icon_metrics = AsyncMock(
                return_value={"homeScreenWidth": 320, "homeScreenHeight": 568})
            with (
                patch("pymobiledevice3.usbmux.list_devices", return_value=[MuxDevice(1, "test", "USB")]),
                patch("pymobiledevice3.lockdown.create_using_usbmux", return_value=lock),
                patch("pymobiledevice3.remote.userspace_tunnel.UserspaceRsdTunnel", return_value=tunnel) as rsd,
                patch("pymobiledevice3.services.springboard.SpringBoardServicesService", return_value=sb),
                patch("pymobiledevice3.services.dvt.instruments.dvt_provider.DvtProvider", service),
                patch("pymobiledevice3.services.dvt.instruments.screenshot.Screenshot", service),
            ):
                async with usb("se") as view:
                    self.assertIsInstance(view, USB)
                self.assertEqual(rsd.called, version.startswith("18"))
                with self.assertRaises(ValueError):
                    async with usb("xr"):
                        self.fail("Wrong profile accepted")
