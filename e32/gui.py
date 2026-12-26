"""A local Tk window. Demo is always the initial mode."""
import asyncio
from contextlib import AsyncExitStack
import math
import time
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk

from . import connect, dimensions, ports
from .screen import AirPlay, usb

MODES = ("Demo", "Control only", "USB snapshots", "AirPlay")


def location(x, y, width, height, size):
    if 0 <= x < width and 0 <= y < height:
        return int(x * size[0] / width), int(y * size[1] / height)
    return None


class Panel:
    def __init__(self, root):
        self.root = root
        root.title("E32   /   iPhone Remote")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.stop)
        root.bind("<Escape>", lambda _: self.stop())
        self.closing = False
        self.task = self.stack = self.phone = self.source = self.press = None
        self.stamp = 0
        self.image = None
        self.mode = tk.StringVar(value="Demo")
        self.profile = tk.StringVar(value="se")
        self.port = tk.StringVar(value="Auto")
        self.armed = tk.BooleanVar()
        self.status = tk.StringVar()
        self.info = tk.StringVar()
        self.coords = tk.StringVar()
        self.inputs = []
        self.motion = []
        self.active = None

        border = ttk.Frame(root, padding=18)
        border.pack()
        side = ttk.Frame(border, width=320)
        side.grid(row=0, column=1, sticky="nw", padx=(22, 0))
        left = ttk.Frame(border, width=332, height=610)
        left.grid(row=0, column=0)
        left.grid_propagate(False)
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(left, highlightthickness=0, bg="#142339", cursor="crosshair")
        self.canvas.grid(row=0, column=0)
        self.canvas.bind("<ButtonPress-1>", self.down)
        self.canvas.bind("<ButtonRelease-1>", self.up)
        self.canvas.bind("<Motion>", self.move)
        ttk.Label(left, textvariable=self.coords).grid(row=1, column=0, pady=4)
        ttk.Label(side, text="E32    /    iPhone Remote", font=("Helvetica", 22, "bold")).pack(anchor="w")
        ttk.Label(side, text="TOUCH V2     +     BLE KEYBOARD", font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(1, 13))
        for title, var, opts in [("View", self.mode, MODES), ("Profile", self.profile, ("se", "xr", "12")),
                                 ("COM", self.port, ("Auto",))]:
            row = ttk.Frame(side)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=title, width=8).pack(side="left")
            combo = ttk.Combobox(row, textvariable=var, values=opts, width=24)
            if title == "COM":
                combo.configure(postcommand=lambda c=combo: c.configure(values=["Auto", *ports()]))
            combo.pack(side="right")
            self.inputs.append((combo, "normal" if title == "Profile" else "readonly"))
        self.toggle = ttk.Button(side, text="Connect", command=self.change)
        self.toggle.pack(fill="x", pady=5)
        self.arm = ttk.Checkbutton(side, text="I verified the phone. Enable live input.", variable=self.armed)
        self.arm.pack(anchor="w")
        ttk.Label(side, textvariable=self.info, wraplength=310, width=36).pack(anchor="w", pady=5)
        self.refresh = ttk.Button(side, text="Refresh USB image", command=lambda: self.schedule(self.snapshot))
        self.refresh.pack(fill="x")
        ttk.Separator(side).pack(fill="x", pady=9)
        self.row(side, [("Home", "button", "home"), ("Switcher", "button", "switcher"), ("Lock", "button", "lock")])
        self.row(side, [("Volume −", "button", "volumeDown"), ("Volume +", "button", "volumeUp")])
        self.row(side, [("Pinch in", "zoom", False), ("Pinch out", "zoom", True)])
        self.entry = ttk.Entry(side, width=32)
        self.entry.pack(fill="x", pady=(10, 4))
        send = ttk.Button(side, text="Type text   ·   US ASCII", command=self.type_text)
        send.pack(fill="x")
        self.motion.append(send)
        self.row(side, [("Backspace", "key", "backspace"), ("Tab", "key", "tab"), ("Enter", "key", "enter")])
        self.row(side, [(label, "key", key) for label, key in zip("←↑↓→", ("left", "up", "down", "right"))])
        ttk.Label(side, textvariable=self.status, wraplength=315, width=36).pack(anchor="w", pady=7)
        ttk.Label(side, text="Esc closes the session and the window.", font=("Helvetica", 11)).pack(anchor="w")
        self.layout("se")
        self.idle()

    def row(self, side, items):
        bar = ttk.Frame(side)
        bar.pack(fill="x", pady=1)
        for label, kind, value in items:
            button = ttk.Button(bar, text=label, width=6, command=lambda k=kind, v=value: self.act(k, v))
            button.pack(side="left", expand=True, fill="x")
            self.motion.append(button)

    def layout(self, profile):
        self.size = dimensions(profile)
        k = min(320 / self.size[0], 560 / self.size[1])
        self.w, self.h = (round(v * k) for v in self.size)
        self.canvas.config(width=self.w, height=self.h)
        self.coords.set(f"{self.size[0]} × {self.size[1]} pt")

    def backdrop(self, title):
        c = self.canvas
        c.delete("all")
        self.image = None
        c.create_text(self.w / 2, self.h * .37, text="E32", fill="#66e5c4", font=("Helvetica", 35, "bold"))
        c.create_text(self.w / 2, self.h * .53, text=title, width=self.w - 24, fill="white",
                      justify="center", font=("Helvetica", 15))
        c.create_text(self.w / 2, self.h - 32, text="PORTRAIT     /     1×", fill="#9db0ce", font=("Helvetica", 11))

    def idle(self):
        self.backdrop("Choose a view and connect")
        self.info.set("SE · 320×568    XR · 414×896\nOr enter custom portrait points.")
        self.status.set("Disconnected. Demo works offline.")
        self.toggle.config(text="Connect")
        self.arm.config(state="disabled")
        self.refresh.config(state="disabled")
        for combo, state in self.inputs:
            combo.config(state=state)
        for btn in self.motion:
            btn.config(state="disabled")

    def schedule(self, func):
        if self.task and not self.task.done():
            self.status.set("Busy. No action queued.")
            return
        self.task = asyncio.create_task(self.guarded(func))

    async def guarded(self, func):
        try:
            await func()
        except ValueError as exc:
            self.status.set(str(exc))
        except Exception as exc:
            await self.disconnect()
            self.status.set(f"{type(exc).__name__} · {str(exc)[:155] or 'Check the setup guide.'}")

    def change(self):
        if self.stack and self.task and not self.task.done():
            self.task.cancel()
            self.task = asyncio.create_task(self.cancel_and_disconnect(self.task))
        else:
            self.schedule(self.disconnect if self.stack else self.start)

    async def cancel_and_disconnect(self, current):
        await asyncio.gather(current, return_exceptions=True)
        await self.disconnect()

    async def start(self):
        profile, mode = self.profile.get(), self.mode.get()
        self.layout(profile)
        self.status.set("Connecting…")
        self.toggle.config(text="Connecting…")
        for combo, _ in self.inputs:
            combo.config(state="disabled")
        stack = AsyncExitStack()
        try:
            port = self.port.get() if mode != "Demo" and self.port.get() != "Auto" else None
            self.phone = await stack.enter_async_context(connect(profile, live=mode != "Demo", port=port))
            if mode == "AirPlay":
                self.source = stack.enter_context(AirPlay(profile))
                self.info.set(f"Screen Mirroring → {self.source.name}\nTemporary password   {self.source.password}")
                self.backdrop("Waiting for AirPlay…")
            elif mode == "USB snapshots":
                self.source = await stack.enter_async_context(usb(profile))
                self.info.set("USB snapshot · tap within 4 seconds.\nRefresh before the next gesture.")
                await self.snapshot()
                self.refresh.config(state="normal")
            else:
                self.info.set("Click to tap. Hold or drag to swipe.\nPinch uses the centre of the screen.")
                self.backdrop("Demo · no device" if mode == "Demo" else "Touch pad · watch the phone")
        except BaseException:
            await stack.aclose()
            self.phone = self.source = None
            self.idle()
            raise
        self.stack, self.active = stack, mode
        self.arm.config(state="disabled" if mode == "Demo" else "normal")
        for btn in self.motion:
            btn.config(state="normal")
        self.toggle.config(text="Disconnect")
        self.status.set("Demo · simulated reports" if mode == "Demo" else "Live board connected. Input is off.")

    async def disconnect(self):
        stack, self.stack = self.stack, None
        self.phone = self.source = self.active = self.press = None
        self.stamp = 0
        self.armed.set(False)
        self.entry.delete(0, "end")
        self.idle()
        if stack:
            await stack.aclose()

    def draw(self, image, stamp):
        self.image = ImageTk.PhotoImage(image.resize((self.w, self.h), Image.Resampling.BILINEAR))
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.image, anchor="nw")
        self.stamp = stamp

    async def snapshot(self):
        self.stamp = 0
        self.backdrop("Reading USB…")
        start = time.monotonic()
        self.draw(await self.source.frame(), start)
        self.status.set("Snapshot received. Check the phone before input.")

    def position(self, event):
        return location(event.x, event.y, self.w, self.h, self.size)

    def move(self, event):
        if pos := self.position(event):
            self.coords.set(f"x  {pos[0]}     y  {pos[1]}    ·    points")

    def ready(self):
        if not self.stack:
            return False
        if self.active != "Demo" and not self.armed.get():
            self.status.set("Check the BLE target, then enable live input.")
            return False
        if self.source and (self.image is None or time.monotonic() - self.stamp > (1 if self.active == "AirPlay" else 4)):
            self.status.set("Waiting for a fresh frame. Refresh USB or check mirroring.")
            return False
        return True

    def down(self, event):
        self.press = None
        if (not self.task or self.task.done()) and self.ready() and (pos := self.position(event)):
            self.press = time.monotonic(), pos

    def up(self, event):
        old, self.press = self.press, None
        if not old or not (end := self.position(event)):
            return
        stamp, start = old
        ms = round(1000 * (time.monotonic() - stamp))
        if math.dist(start, end) < 5:
            self.act("tap", *start, min(1000, max(65, ms)))
        else:
            self.act("swipe", *start, *end, min(3000, max(120, ms)))

    def type_text(self):
        self.act("text", self.entry.get())

    def act(self, kind, *args):
        async def send():
            if not self.ready():
                return
            if kind == "zoom":
                w, h = self.size
                a, b = w // 8, w // 3
                if not args[0]:
                    a, b = b, a
                state = await self.phone.pinch(w // 2, h // 2, a, b)
            else:
                state = await getattr(self.phone, kind)(*args)
            if kind == "text":
                self.entry.delete(0, "end")
            if self.active == "Demo":
                self.backdrop("Simulated\n" + self.phone.wire.last)
            if self.active == "USB snapshots":
                await asyncio.sleep(.2)
                await self.snapshot()
            if self.active == "AirPlay":
                self.stamp = time.monotonic()
                self.backdrop("Waiting for next frame…")
            self.status.set(f"{self.active} · {kind} · {state['sent']} reports total. Verify the effect.")
        self.schedule(send)

    def tick(self):
        if self.active == "AirPlay":
            try:
                packet = self.source.poll(self.stamp)
                if packet:
                    self.draw(packet[1], packet[0])
                elif self.image and time.monotonic() - self.stamp > 1:
                    self.backdrop("AirPlay paused")
            except (RuntimeError, ValueError) as exc:
                self.stamp = 0
                self.armed.set(False)
                self.backdrop("Check AirPlay")
                self.status.set(str(exc))
        if self.active == "USB snapshots" and self.image and time.monotonic() - self.stamp > 4:
            self.backdrop("Snapshot expired\nRefresh USB image")

    def stop(self):
        self.closing = True


async def main():
    root = tk.Tk()
    panel = Panel(root)
    try:
        while not panel.closing:
            root.update()
            panel.tick()
            await asyncio.sleep(.016)
    finally:
        if panel.task and not panel.task.done():
            panel.task.cancel()
            await asyncio.gather(panel.task, return_exceptions=True)
        await panel.disconnect()
        root.destroy()
