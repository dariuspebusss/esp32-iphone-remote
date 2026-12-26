"""Run with python -m e32. Physical input requires --live."""
import argparse
import asyncio
import getpass
import json
from pathlib import Path
import sys

from . import BUTTONS, connect, dimensions, ports
from .serial import choose


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile", default="se", help="se, xr, 12, or portrait WxH in points")
    p.add_argument("--live", action="store_true", help="enable real board input or USB capture")
    p.add_argument("--port", help="COM path, required when multiple boards are present")
    commands = p.add_subparsers(dest="action", required=True)
    for name in ("gui", "ports", "status", "text"):
        commands.add_parser(name)
    commands.add_parser("check-port").add_argument("path")
    commands.add_parser("shot").add_argument("png", type=Path)
    commands.add_parser("button").add_argument("name", choices=BUTTONS)
    key = commands.add_parser("key")
    key.add_argument("name")
    key.add_argument("--modifier", type=int, default=0)
    for name, args in [("tap", "x y"), ("swipe", "x y end_x end_y"), ("pinch", "x y start end")]:
        sub = commands.add_parser(name)
        for arg in args.split():
            sub.add_argument(arg, type=int)
        if name == "tap":
            sub.add_argument("--hold", type=int, default=65)
            sub.add_argument("--double", action="store_true")
        else:
            sub.add_argument("--ms", type=int, default=260 if name == "swipe" else 360)
            if name == "swipe":
                sub.add_argument("--pause", type=int, default=0)
    return p


async def run(a):
    if a.action == "gui":
        from .gui import main
        return await main()
    if a.action == "ports":
        print(json.dumps(ports()))
        return
    if a.action == "check-port":
        print(choose(a.path))
        return
    dimensions(a.profile)
    if a.action == "shot":
        if not a.live or a.png.suffix.lower() != ".png":
            raise ValueError("Use --live shot NEWFILE.png to save one real USB screenshot")
        from .screen import usb
        async with usb(a.profile) as view:
            image = await view.frame()
        with a.png.open("xb") as out:
            image.save(out, format="PNG")
        print(f"Saved {image.width} × {image.height}")
        return
    kwargs = {k: v for k, v in vars(a).items() if k not in ("profile", "port", "live", "action")}
    if a.action == "text":
        kwargs = {"value": getpass.getpass("Printable US text (hidden): ")}
    async with connect(a.profile, live=a.live, port=a.port) as device:
        status = await getattr(device, a.action)(**kwargs)
        print(json.dumps({"mode": "live" if a.live else "simulation", "status": status}))


if __name__ == "__main__":
    import os
    os.umask(0o077)
    try:
        asyncio.run(run(parser().parse_args()))
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as exc:
        sys.exit(f"{type(exc).__name__}: {exc or 'Check the setup and inspect the phone.'}")
