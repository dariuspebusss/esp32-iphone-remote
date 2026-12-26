# Automation reference

Run from the checkout root. The CLI and the Python API default to simulation. Explicit `--live` or `live=True` enables a physical action. `ports` only enumerates compatible devices. The GUI has a separate live-input checkbox. Close the GUI before opening a second serial session.

## CLI cookbook

```bash
source .venv/bin/activate
python -m e32 --help
python -m e32 ports
python -m e32 --profile se status
python -m e32 --profile xr tap 207 448
python -m e32 --profile se tap 160 284 --hold 700
python -m e32 --profile se tap 160 284 --double
python -m e32 --profile se swipe 160 426 160 142 --ms 300 --pause 0
python -m e32 --profile se pinch 160 284 32 96
python -m e32 key a --modifier 2
python -m e32 key backspace
python -m e32 text
python -m e32 button home
```

In simulation, status is synthetic even if the device is plugged in. For a live, read-only status check use `python -m e32 --live --profile se status`. If multiple boards are connected, specify `--port /dev/cu.YOUR_BOARD` before the subcommand. `text` reads a hidden interactive prompt instead of placing typed content in a shell command. Do not enter secrets. `shot` requires `--live` and a new PNG filename. It uses USB directly without opening COM.

## Python API

```python
import asyncio
from e32 import connect

async def demo():
    async with connect("se") as phone:
        await phone.tap(160, 284)
        await phone.swipe(160, 426, 160, 142, ms=300)
        await phone.pinch(160, 284, 32, 96)
        await phone.text("Hello E32")
        await phone.key("a", modifier=8)
        await phone.button("home")
        print(await phone.status())

asyncio.run(demo())
```

This sequence demonstrates independent primitives in simulation. On a real phone, every step needs a known starting screen and confirmation before moving on. See [the live Notes example](../examples/first_run.py). Reuse one `async with connect(profile, live=True, port=...)` per session. It serializes input. Do not run independent processes against the same board.

| Call | Contract |
|---|---|
| `status()` | Check state and counters. No intentional BLE gesture. |
| `tap(x, y, hold=65, double=False)` | One or two taps. Hold 30–1000 ms. Double is keyword only. |
| `swipe(x, y, end_x, end_y, ms=260, pause=0)` | Finger travels from start to end. 100–3000 ms. Initial hold 0–950 ms. Steps capped at 180. |
| `pinch(x, y, start, end, ms=360)` | Two horizontal radii in points. Minimum 12. Both fingertips must fit. Larger end radius spreads fingers. 100–1500 ms. |
| `text(value)` | 1–500 printable US ASCII characters. Full string validated before first key. No implicit Return. A transport failure can leave partial text. |
| `key(name, modifier=0)` | One printable character or `enter escape backspace tab space right left down up delete`. Left modifier bits are Ctrl 1, Shift 2, Alt 4 and Command 8. |
| `button(name)` | `home switcher volumeDown volumeUp lock`. Switcher sends two consumer Menu presses. |
| `usb(profile)` | Async context in `e32.screen`. `await view.frame()` returns a Pillow RGB image. |
| `AirPlay(profile)` | Synchronous context in `e32.screen`. `await view.frame(timeout=5)` waits for a new frame. |

### Coordinates

Use an upright phone. Origin is top left. x increases right, y increases down. `0 ≤ x < width` and `0 ≤ y < height`. The SE screenshot is usually 640 × 1136 pixels but its profile is 320 × 568 points. The XR reference is 828 × 1792 pixels and 414 × 896 points. Do not multiply a point by the screen scale a second time.

1. For a full, unpadded frame, `x_pt = x_px × width_pt / width_px`. Use the same rule for y with height.
2. Normalize only in `Remote.point` using `round(x_pt × 10000 / width_pt)` and its y equivalent.
3. Example on SE, `(320, 568) px → (160, 284) pt → (5000, 5000) HID`. XR centre gives the same HID pair.
4. Scaling a coordinate does not guarantee a button stays in the same place. Verify each new model, font size, app version and layout. Long labels can wrap. Safe areas differ.

## Local text recognition

Optional macOS Vision support uses the installed Apple SDK. It reads a PNG from memory and returns text boxes in points. The example prints only the selected coordinates. No full OCR dump or image file is required.

```bash
mkdir -p .tools
xcrun swiftc -O e32/vision.swift -o .tools/vision
.venv/bin/python -m examples.observe
```

The first run uses a generated Settings label. For a real **read-only** attempt, first complete [USB setup](SCREEN.md#usb-snapshots), put a single intended test label on screen, then run

```bash
.venv/bin/python -m examples.observe --usb --profile se --label Settings
```

`await e32.vision.read(image, profile)` returns dictionaries with `text`, `confidence`, `x`, `y`, `width` and `height`. The x and y values are the box centre. `unique(lines, label)` expects an exact trimmed match, rejects multiple instances and uses 0.9 as the default minimum confidence. Confidence alone cannot verify a target. A matching title may not be a tappable control. Check a second screen landmark, role and region. OCR time varies and may outlast a transient screen.

## An example of a guarded step

For a harmless local test app with one button labelled **Next**, a page title **Step one** and a destination label **Step two**, the following function reads twice, checks for drift and acts once. It does not open a device by itself. Pass a connected `phone`, an open `view` and the same profile to it. Only use on that known fixture after verifying the physical target. Adapt labels and layout rules for your application.

```python
import asyncio
import math
from e32.vision import read, unique

async def next_step(phone, view, profile):
    async def target():
        lines = await read(await view.frame(), profile)
        unique(lines, "Step one")
        x, y = unique(lines, "Next")
        if not (0.25 < x / phone.width < 0.75 and 0.65 < y / phone.height < 0.9):
            raise ValueError("Unexpected button location")
        return x, y

    first, second = await target(), await target()
    if math.dist(first, second) > 3:
        raise ValueError("The page moved")
    await phone.tap(*second)
    async with asyncio.timeout(6):
        while True:
            lines = await read(await view.frame(), profile)
            if any(row["text"] == "Step two" for row in lines):
                unique(lines, "Step two")
                return
            await asyncio.sleep(.15)
```

A timeout means the result is unknown. Reobserve. Never put the tap inside the verification loop. For speed, cache layout hints by profile and app version, keep the same session and wait on new frames. Do not cache the fact that a sensitive screen is safe to act on.

## Serial contract

```text
s
[STATUS] protocol=2 mtu=185 touch=1 keyboard=1 home=1 map=400 conn=0 enc=1 orient=0 sent=0 fail=0
tap 5000 5000 65
[OK] tap (5000,5000)
s
[STATUS] protocol=2 mtu=185 touch=1 keyboard=1 home=1 map=400 conn=0 enc=1 orient=0 sent=3 fail=0
```

Illustrative transcript. Commands are ASCII lines on COM, LF terminated. Ignore boot and BLE log lines. Require `protocol=2`, `map=400`, `orient=0`, `mtu>=34`, `conn>=0` and `touch=keyboard=home=enc=1`. A response deadline is 2 s for status or 6 s for a gesture.

| Command | Expected acknowledgement prefix | Increment of sent |
|---|---|---|
| `tap x y hold` | `[OK] tap` | 3 |
| `swipe x1 y1 x2 y2 ms n pause` | `[OK] swipe` | n + 3 |
| `pinch x y r1 r2 ms n` | `[OK] pinch` | n + 3 |
| `key modifier code ms` | `[OK] key` | 2 |
| `home` | `[OK] home` | 2 |
| `switcher` | `[OK] consumer` | 4 |
| `lock`, `volumeUp`, `volumeDown` | `[OK] consumer` | 2 |

The host reads status before a sequence and after each command, checks the expected increment, unchanged connection handle and unchanged failure count. A missing reply, cancellation or counter discrepancy blocks further use of that session. No automatic replay. The firmware help command `?` also lists experimental lower-level commands for rotation, multiple fingers and orientation. The high-level API intentionally limits itself to checked portrait operations. Never forward untrusted raw serial strings.
