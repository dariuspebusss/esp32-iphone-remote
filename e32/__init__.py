"""Local ESP32-S3 iPhone controller. Coordinates are portrait screen points."""
import asyncio
from contextlib import asynccontextmanager
import math
import re

from . import keys
from .serial import Simulator, Wire, ports

PROFILES = {"se": (320, 568), "xr": (414, 896), "12": (390, 844)}
BUTTONS = ("home", "switcher", "volumeDown", "volumeUp", "lock")


def integer(v, lo, hi):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError(f"Expected an integer between {lo} and {hi}")
    return v


def dimensions(profile):
    if profile in PROFILES:
        return PROFILES[profile]
    match = re.fullmatch(r"(\d{3,4})x(\d{3,4})", profile)
    if not match:
        raise ValueError("Choose se, xr, 12 or enter portrait points, e.g. 393x852")
    w, h = map(int, match.groups())
    return integer(w, 240, 1600), integer(h, w + 1, 3200)


def parse_status(reply):
    state = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)", reply)}
    need = dict(protocol=2, touch=1, keyboard=1, home=1, map=400, enc=1, orient=0)
    if (not reply.startswith("[STATUS] ") or any(state.get(k) != v for k, v in need.items())
            or state.get("mtu", 0) < 34 or any(state.get(k, -1) < 0 for k in ("conn", "sent", "fail"))):
        raise RuntimeError("Touch v2 not ready. Check BLE pairing, portrait, MTU and all three HID channels.")
    return state


class Remote:
    def __init__(self, wire, profile):
        self.width, self.height = dimensions(profile)
        self.wire = wire
        self.lock = asyncio.Lock()
        self.blocked = False
        self.last = None

    def point(self, x, y):
        values = []
        for v, limit in ((x, self.width), (y, self.height)):
            if type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v < limit:
                raise ValueError("Position outside the phone")
            values.append(str(round(v * 10000 / limit)))
        return " ".join(values)

    async def _check(self, expected=0):
        current = parse_status(await self.wire.query("s"))
        if self.last and (current["conn"] != self.last["conn"] or current["fail"] != self.last["fail"]
                          or current["sent"] != self.last["sent"] + expected):
            raise RuntimeError("BLE counter or connection changed. Inspect the phone. Do not retry blindly.")
        self.last = current
        return current.copy()

    async def _run(self, commands):
        async with self.lock:
            if self.blocked:
                raise RuntimeError("Session stopped. Inspect the phone before reconnecting.")
            try:
                status = await self._check()
                for index, (cmd, reports, delay) in enumerate(commands):
                    if index:
                        await asyncio.sleep(delay)
                    word = cmd.split()[0]
                    if word in BUTTONS and word != "home":
                        word = "consumer"
                    if (await self.wire.query(cmd)).split()[:2] != ["[OK]", word]:
                        raise RuntimeError("Missing or unexpected HID acknowledgement. Inspect the phone.")
                    status = await self._check(reports)
                return status
            except BaseException:
                self.blocked = True
                raise

    async def status(self):
        return await self._run([])

    async def tap(self, x, y, hold=65, *, double=False):
        cmd = f"tap {self.point(x, y)} {integer(hold, 30, 1000)}"
        return await self._run([(cmd, 3, .056)] * (2 if double else 1))

    async def swipe(self, x, y, end_x, end_y, ms=260, pause=0):
        start, end = self.point(x, y), self.point(end_x, end_y)
        n = min(180, max(6, round(integer(ms, 100, 3000) / 15)))
        cmd = f"swipe {start} {end} {ms} {n} {integer(pause, 0, 950)}"
        return await self._run([(cmd, n + 3, 0)])

    async def pinch(self, x, y, start, end, ms=360):
        center = self.point(x, y)
        limit = int(min(x, self.width - 1 - x))
        if start == end:
            raise ValueError("Choose different radii")
        a, b = [round(integer(r, 12, limit) * 10000 / self.width) for r in (start, end)]
        n = max(6, round(integer(ms, 100, 1500) / 15))
        return await self._run([(f"pinch {center} {a} {b} {ms} {n}", n + 3, 0)])

    async def button(self, name):
        if name not in BUTTONS:
            raise ValueError("Unknown consumer control")
        return await self._run([(name, 4 if name == "switcher" else 2, 0)])

    async def key(self, name, modifier=0):
        """Modifier bits Ctrl=1, Shift=2, Alt=4, Command=8."""
        if name in keys.NAMES:
            code = keys.NAMES[name]
        elif len(name) == 1 and name in keys.US:
            shift, code = keys.US[name]
            modifier = integer(modifier, 0, 255) | shift
        else:
            raise ValueError("Unknown key")
        return await self._run([(f"key {integer(modifier, 0, 255)} {code} 68", 2, 0)])

    async def text(self, value):
        return await self._run([(f"key {m} {code} {68 if m else 51}", 2, .018)
                                for m, code in keys.encode(value)])


@asynccontextmanager
async def connect(profile, *, live=False, port=None):
    """Defaults to simulation even when hardware is present."""
    dimensions(profile)
    if not live and port is not None:
        raise ValueError("A physical port requires live=True")
    wire = Wire(port) if live else Simulator()
    try:
        remote = Remote(wire, profile)
        await remote.status()
        yield remote
    finally:
        wire.close()
