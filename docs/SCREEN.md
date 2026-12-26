# Seeing the phone

The read channel is independent of BLE input. **Control only** needs no capture setup. The GUI opens its board first. For screen-only use, the Python USB and AirPlay examples below work independently of the board. Never assume that the mirrored phone is the Bluetooth peer.

## USB snapshots

Use a second cable directly from iPhone to Mac. Keep the Mac-to-ESP cable connected for control. In Finder select the phone and confirm **Trust** on both ends. Leave only one iPhone connected and unlock it. The controller does not silently pair a new device.

1. For iOS versions with [Developer Mode](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device), enable it on a development phone if you want to use DVT. It may require pairing in Xcode, a restart and confirmation. iOS 15 does not have that switch. If you prefer to leave it off, use another view.
2. With the phone unlocked, prepare the matching developer disk image using Xcode or the installed [pymobiledevice3](https://github.com/doronz88/pymobiledevice3) command below. Mounting can download files and contact Apple for personalization. The image may need remounting after reboot.
3. Choose the correct portrait profile and try **USB snapshots → Connect**. The GUI requests one frame at connection, on refresh and after input. Four seconds after acquisition starts the GUI discards its displayed image and blocks further input until refresh. Use the physical phone to verify the result if capture fails.

```bash
.venv/bin/python -m pymobiledevice3 mounter auto-mount
```

For an explicit one-off **file** capture on a trusted test screen, run the following command. Pick a new filename. The CLI refuses to overwrite a file. The GUI does not automatically save screenshots.

```bash
.venv/bin/python -m e32 --live --profile se shot sample.png
```

For a persistent session the host identifies the single USB phone, reads SpringBoard dimensions, checks the selected profile, opens a DVT provider and reuses the screenshot service. The iOS 15 branch uses lockdown. The iOS 17+ branch opens a userspace RSD tunnel for the same identifier and checks it again. Older iOS 17 releases can have different tunnel requirements. Use the [troubleshooting guide](TROUBLESHOOTING.md) if the tunnel or DVT service fails. No app is installed on the iPhone by this code.

```python
import asyncio
from e32.screen import usb

async def inspect():
    async with usb("se") as view:
        first = await view.frame()
        second = await view.frame()
        print(first.size, second.size)

asyncio.run(inspect())
```

## AirPlay

The included build targets **Apple Silicon**. Install [Homebrew](https://brew.sh/), Apple Command Line Tools and [Miniforge](https://github.com/conda-forge/miniforge) or another working conda. Check `conda --version` from Terminal. If you installed conda in a custom location, place its bin directory on PATH. The install step can download several hundred MB. From this checkout run

```bash
bash Install.command
brew install libplist openssl@3
bash AirPlay.command
bash Remote.command
```

`AirPlay.command` builds UxPlay **v1.73.7** at commit `df67c212a433cf6dda3676dd40c097900d24e645`. It uses a dedicated conda prefix at `.tools/gst` and a small plugin directory under `.airplay/`. The command checks decoder dependencies and decodes three synthetic frames without broadcasting a receiver. You can override `E32_GST_ROOT` with an absolute prefix path. Use the same value at build and runtime. Rebuild after moving the checkout or changing the prefix.

1. Connect the phone and Mac to the same trusted Wi-Fi. Allow the chosen receiver local network access if prompted. Disconnect other mirroring sessions.
2. Select **AirPlay** and the phone profile. Click **Connect**. The Mac creates a temporary receiver name and six-digit password. Only share it with the intended phone.
3. Open [Screen Mirroring in Control Centre](https://support.apple.com/en-us/102661). Swipe up from the bottom on the original SE, or down from the top right on XR. Choose the displayed E32 receiver and enter its password.
4. Verify the actual displayed phone and BLE target. Enable input. Click or drag inside the image. While mirroring, the phone does not require the USB screenshot cable. COM stays attached.
5. On the phone choose **Stop Mirroring**. Click **Disconnect** or press Esc. The app closes the receiver and cleans up its temporary configuration on normal exit.

The receiver requests H.264 at up to 60 fps. Actual speed and end-to-end delay depend on the network, phone and decoder. A one-buffer GStreamer queue drops old frames. The private pipe carries YUV4MPEG2 I420 packets. The Mac keeps only the latest complete packet for display, converts it to RGB and removes side padding only when both bars are black and the geometry fits. Portrait alignment must be confirmed on each phone. If the stream is static, no fresh packet may arrive. Look at the phone before resuming.

```python
import asyncio
from e32.screen import AirPlay

async def inspect():
    with AirPlay("xr") as view:
        print(view.name, view.password)  # On a private terminal only
        frame = await view.frame(timeout=90)
        print(frame.size)

asyncio.run(inspect())
```

## Privacy and timing

Use the app only with permission. Screen contents may include notifications and private information. Apps and iOS may limit capture or signal that the screen was captured. Never rely on an absence of notifications. The app uses no remote image analysis service. Its AirPlay receiver is discoverable on the local network while active. Avoid public networks. No audio is requested.

A timestamp records when a full frame arrived on the Mac. It cannot tell when the phone rendered it. After a tap, require fresh visual evidence of the expected transition. If verification times out, inspect the screen before deciding what to do. Never send the same action automatically just because an image is late.
