"""Run on a desktop with Tk. Exercise the demo only, in a hidden window."""
import asyncio
import tkinter as tk
from unittest.mock import patch

from e32.gui import Panel


async def check():
    root = tk.Tk()
    root.withdraw()
    try:
        panel = Panel(root)
        with patch("e32.Wire", side_effect=AssertionError):
            await panel.start()
            assert panel.active == "Demo"
            panel.act("tap", 160, 284, 65)
            await panel.task
            assert panel.phone.wire.last == "tap 5000 5000 65"
            panel.act("text", "Hello")
            await panel.task
            assert panel.phone.last["sent"] == 13
            await panel.disconnect()
            assert not panel.ready()
        print("Offline GUI OK")
    finally:
        root.destroy()


if __name__ == "__main__":
    asyncio.run(check())
