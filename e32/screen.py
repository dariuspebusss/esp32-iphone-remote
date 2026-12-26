"""Independent, opt-in views. No serial commands or persistent frames."""
import asyncio
from contextlib import AsyncExitStack, asynccontextmanager
from io import BytesIO
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
import threading
import time

from PIL import Image

from . import dimensions

BASE = Path(__file__).resolve().parents[1] / ".airplay"
GST = Path(os.environ.get("E32_GST_ROOT", BASE.parent / ".tools/gst"))


def fit(image, profile, *, air=False):
    """Only accept matching aspect ratios or verified black side bars."""
    w, h = dimensions(profile)
    width, height = image.size
    ratio = w / h
    if abs(width / height - ratio) <= ratio * (.014 if air else .002):
        return image
    if air:
        inner = round(height * ratio)
        pad = (width - inner) // 2
        if pad > 8:
            bars = (image.crop((0, 0, pad - 4, height)),
                    image.crop((pad + inner + 4, 0, width, height)))
            if all(max(v[1] for v in b.getextrema()) <= 18 for b in bars):
                return image.crop((pad, 0, pad + inner, height))
    raise ValueError("Frame mismatch. Check the profile, Display Zoom, portrait orientation and side bars.")


class USB:
    def __init__(self, source, profile):
        self.source = source
        self.profile = profile

    async def frame(self):
        data = await asyncio.wait_for(self.source.get_screenshot(), 5)
        with Image.open(BytesIO(data)) as img:
            return fit(img.convert("RGB"), self.profile)


@asynccontextmanager
async def usb(profile):
    """One trusted physical iPhone, one long-lived screenshot service."""
    from pymobiledevice3.usbmux import list_devices
    from pymobiledevice3.lockdown import create_using_usbmux
    from pymobiledevice3.services.springboard import SpringBoardServicesService
    from pymobiledevice3.services.dvt.instruments.dvt_provider import DvtProvider
    from pymobiledevice3.services.dvt.instruments.screenshot import Screenshot

    async with AsyncExitStack() as stack:
        async with asyncio.timeout(25):
            devices = [d for d in await list_devices() if d.is_usb]
            if len(devices) != 1:
                raise RuntimeError("Connect exactly one trusted iPhone by USB")
            uid = devices[0].serial
            lock = await stack.enter_async_context(await create_using_usbmux(
                serial=uid, autopair=False, connection_type="USB"))
            if not lock.paired or lock.udid != uid or not lock.product_type.startswith("iPhone"):
                raise RuntimeError("Unlock the iPhone and confirm Trust on the phone and Mac")
            async with SpringBoardServicesService(lock) as sb:
                info = await sb.get_homescreen_icon_metrics()
            actual = (info["homeScreenWidth"], info["homeScreenHeight"])
            if actual != dimensions(profile):
                raise ValueError(f"Select the measured profile {actual[0]}x{actual[1]}")
            provider = lock
            if int(lock.product_version.split(".")[0]) >= 17:
                from pymobiledevice3.remote.userspace_tunnel import UserspaceRsdTunnel
                provider = await stack.enter_async_context(UserspaceRsdTunnel(serial=uid, autopair=False))
                if provider.udid != uid:
                    raise RuntimeError("Tunnel identity changed")
            dvt = await stack.enter_async_context(DvtProvider(provider))
            source = await stack.enter_async_context(Screenshot(dvt))
        yield USB(source, profile)


def frames(stream):
    size = None
    while line := stream.readline(512):
        if line.startswith(b"YUV4MPEG2 "):
            params = {x[:1]: x[1:] for x in line.split()[1:]}
            width, height = int(params[b"W"]), int(params[b"H"])
            if not (160 <= width <= 3000 and 160 <= height <= 3000
                    and width % 2 == height % 2 == 0 and params[b"C"].startswith(b"420")):
                raise ValueError("Expected bounded even I420 video")
            size = width * height * 3 // 2
            continue
        if not size or not line.startswith(b"FRAME") or not line.endswith(b"\n"):
            raise ValueError("Invalid Y4M stream")
        data = stream.read(size)
        if len(data) != size:
            raise EOFError("Partial frame")
        yield time.monotonic(), width, height, data


def decode(packet, profile):
    import cv2
    import numpy as np
    _, width, height, data = packet
    raw = np.frombuffer(data, np.uint8).reshape((height * 3 // 2, width))
    image = Image.fromarray(cv2.cvtColor(raw, cv2.COLOR_YUV2RGB_I420))
    return fit(image, profile, air=True)


def gst_env():
    return dict(PATH=f"{GST}/bin:/usr/bin:/bin:/usr/sbin:/sbin", HOME=str(Path.home()),
                GST_PLUGIN_SYSTEM_PATH_1_0=str(BASE / "plugins"),
                GST_REGISTRY=str(BASE / "registry.bin"),
                GST_PLUGIN_SCANNER=str(GST / "libexec/gstreamer-1.0/gst-plugin-scanner"),
                LC_ALL="C")


class AirPlay:
    """One producer. Keep only the newest complete frame, with its receipt time."""
    def __init__(self, profile):
        self.profile = profile
        self.name = "E32 " + secrets.token_hex(2).upper()
        self.password = str(100000 + secrets.randbelow(900000))
        self.latest = None
        self.ended = False

    def _read(self, rd):
        try:
            with os.fdopen(rd, "rb", buffering=262144) as stream:
                for packet in frames(stream):
                    self.latest = packet
        except (OSError, EOFError, ValueError, KeyError):
            pass
        finally:
            self.ended = True

    def poll(self, after=0):
        if self.ended or self.proc.poll() is not None:
            raise RuntimeError("Receiver stopped. Check the AirPlay installation, then reconnect.")
        packet = self.latest
        if not packet or packet[0] <= after or time.monotonic() - packet[0] > 1:
            return None
        return packet[0], decode(packet, self.profile)

    async def frame(self, timeout=5):
        """Wait for a complete packet received after this call."""
        start = time.monotonic()
        async with asyncio.timeout(timeout):
            while not (result := self.poll(start)):
                await asyncio.sleep(.016)
            return result[1]

    def __enter__(self):
        if not (BASE / "build/uxplay").is_file() or not (GST / "bin/gst-inspect-1.0").is_file():
            raise RuntimeError("Run AirPlay.command first")
        self.tmp = tempfile.TemporaryDirectory()
        try:
            conf = Path(self.tmp.name) / "receiver"
            conf.write_text("pw " + self.password + "\n")
            rd, wr = os.pipe()
            try:
                sink = ("queue max-size-buffers=1 max-size-time=0 max-size-bytes=0 leaky=downstream "
                        f"! video/x-raw,format=I420 ! y4menc ! fdsink fd={wr}")
                cmd = [str(BASE / "build/uxplay"), "-rc", str(conf), "-n", self.name,
                       "-nh", "-m", "-as", "0", "-vsync", "no", "-s", "1920x1080@60",
                       "-fps", "60", "-vd", "avdec_h264 max-threads=2 thread-type=slice", "-vs", sink]
                self.proc = subprocess.Popen(cmd, pass_fds=(wr,), env=gst_env(), cwd=self.tmp.name,
                                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                             stderr=subprocess.DEVNULL)
            except BaseException:
                os.close(rd)
                raise
            finally:
                os.close(wr)
            self.thread = threading.Thread(target=self._read, args=(rd,), daemon=True)
            self.thread.start()
            return self
        except BaseException:
            self.tmp.cleanup()
            raise

    def __exit__(self, *exc):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.thread.join(1)
        self.latest = None
        self.password = ""
        self.tmp.cleanup()
