"""Offline by default. For live use, focus a blank local note on the paired phone."""
import argparse
import asyncio

from e32 import connect


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--profile", default="se")
    args = parser.parse_args()
    if args.live:
        if input("Blank note focused on the paired phone? Type NOTE to proceed: ") != "NOTE":
            return
    async with connect(args.profile, live=args.live) as phone:
        before = await phone.status()
        after = await phone.text("Hello E32")
        print("Live" if args.live else "Demo", "·", after["sent"] - before["sent"], "HID reports")
        if not args.live:
            await phone.tap(phone.width // 2, phone.height // 2)
            await phone.swipe(100, 400, 100, 180)
            print("Last simulated gesture:", phone.wire.last)
        else:
            print("Inspect the note. No Return key was sent.")


if __name__ == "__main__":
    asyncio.run(main())
