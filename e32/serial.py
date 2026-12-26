"""The CH343 side of the Touch v2 bridge. Never touch the native USB port."""
import asyncio
import errno
import fcntl
import os
import re
import struct
import termios
import time
import tty

from serial.tools import list_ports


def ports():
    return sorted(p.device for p in list_ports.comports()
                  if (p.vid, p.pid) == (0x1A86, 0x55D3)
                  and re.fullmatch(r"/dev/cu\.[A-Za-z0-9._-]+", p.device))


def choose(port=None):
    found = ports()
    if port is None and len(found) == 1:
        return found[0]
    if port not in found:
        raise ValueError("Select exactly one Garsonal COM port (CH343 1a86:55d3). Check the data cable.")
    return port


class Wire:
    def __init__(self, port=None):
        self.fd = os.open(choose(port), os.O_RDWR | os.O_NONBLOCK | os.O_NOCTTY)
        try:
            fcntl.ioctl(self.fd, termios.TIOCEXCL)
            tty.setraw(self.fd)
            st = termios.tcgetattr(self.fd)
            st[2] &= ~(termios.HUPCL | termios.CRTSCTS | termios.CSTOPB | termios.PARENB)
            st[2] |= termios.CLOCAL | termios.CREAD | termios.CS8
            st[4] = st[5] = termios.B115200
            st[6][termios.VMIN] = st[6][termios.VTIME] = 0
            termios.tcsetattr(self.fd, termios.TCSANOW, st)
            try:
                fcntl.ioctl(self.fd, termios.TIOCMBIC, struct.pack("I", termios.TIOCM_DTR | termios.TIOCM_RTS))
            except OSError as exc:
                if exc.errno != errno.ENOTTY:
                    raise
            termios.tcflush(self.fd, termios.TCIFLUSH)
            self.pending = b""
        except BaseException:
            self.close()
            raise

    async def query(self, line):
        data = (line + "\n").encode("ascii")
        if os.write(self.fd, data) != len(data):
            raise OSError("Incomplete serial write")
        until = time.monotonic() + (2 if line == "s" else 6)
        while time.monotonic() < until:
            while b"\n" in self.pending:
                raw, self.pending = self.pending.split(b"\n", 1)
                if raw.startswith((b"[OK]", b"[STATUS]", b"[ERR]")):
                    return raw.decode("ascii").strip()
            await asyncio.sleep(.004)
            try:
                self.pending += os.read(self.fd, 4096)
            except BlockingIOError:
                continue
            if len(self.pending) > 12000:
                raise RuntimeError("Invalid serial frame")
        raise TimeoutError("No reply. Check COM and the firmware. Inspect the phone before reconnecting.")

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


class Simulator:
    """In-memory protocol peer. No device discovery or I/O."""
    def __init__(self):
        self.sent = 0
        self.last = "Ready"

    async def query(self, line):
        if line == "s":
            return ("[STATUS] protocol=2 mtu=185 touch=1 keyboard=1 home=1 map=400 "
                    f"conn=0 enc=1 orient=0 sent={self.sent} fail=0")
        fields = line.split()
        name = fields[0]
        if name in ("pinch", "swipe"):
            self.sent += int(fields[6]) + 3
        else:
            self.sent += {"tap": 3, "switcher": 4}.get(name, 2)
        self.last = "keystroke" if name == "key" else line
        if name in ("switcher", "lock", "volumeUp", "volumeDown"):
            name = "consumer"
        return "[OK] " + name

    def close(self):
        pass
