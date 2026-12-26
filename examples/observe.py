"""Observe a single synthetic or real frame. Never touches the phone or saves a picture."""
import argparse
import asyncio
from PIL import Image, ImageDraw, ImageFont

from e32.screen import usb
from e32.vision import read, unique


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--usb", action="store_true", help="read one real frame and print the matched centre")
    parser.add_argument("--profile", default="se")
    parser.add_argument("--label", default="Settings")
    args = parser.parse_args()
    if args.usb:
        async with usb(args.profile) as view:
            image = await view.frame()
    else:
        image = Image.new("RGB", (640, 1136), "white")
        ImageDraw.Draw(image).text((320, 568), "Settings", font=ImageFont.load_default(size=60),
                                   anchor="mm", fill="black")
        args.profile = "se"
    lines = await read(image, args.profile)
    x, y = unique(lines, args.label)
    print(f"One match near ({x:.1f}, {y:.1f}) pt. No input sent.")


if __name__ == "__main__":
    asyncio.run(main())
