# E32 · iPhone Remote

**Control an iPhone from a Mac with one ESP32-S3.** Click a preview to tap, drag to swipe, type into a focused field or build a Python workflow. The board sends Bluetooth LE touch and keyboard reports. The Mac can see the screen through a separate USB or AirPlay connection.

[Începe aici în română](docs/START-RO.md) · [Screen setup](docs/SCREEN.md) · [Python and CLI](docs/AUTOMATION.md) · [AI handoff](AGENTS.md) · [Troubleshooting](docs/TROUBLESHOOTING.md)

```mermaid
flowchart LR
    A["Mac · GUI / Python / CLI"] -->|"USB data to COM · 115200"| B["ESP32-S3 N16R8"]
    B -->|"BLE HID · touch, keys, Home"| C["iPhone · portrait"]
    C -->|"optional USB snapshots"| A
    C -->|"optional AirPlay frames"| A
```

### What to get

| Part | Reference setup |
|---|---|
| Computer | Apple Silicon Mac, [Python 3.13 from python.org](https://www.python.org/downloads/macos/) with Tk. Command Line Tools for the builds. |
| Board | Garsonal ESP32-S3 DevKitC-1 compatible, **N16R8**, 16 MB flash, 8 MB octal PSRAM, CH343 USB serial bridge `1a86:55d3`. Check the bridge and memory before buying. |
| Cable | One USB data cable from Mac to the port labelled **COM**. Use USB-C to USB-C or USB-A to USB-C as appropriate. The second board port stays empty. |
| Phone | An unlocked iPhone you control, Bluetooth enabled, portrait. For USB viewing add a second data cable directly from phone to Mac. For AirPlay use a trusted shared network. |

The iPhone never needs a Lightning adapter for this BLE method. The ESP32 does not receive video. Neither WebDriverAgent nor a jailbreak is part of this design.

### 1 · Try the app without hardware

[Download ZIP](https://github.com/dariuspebusss/esp32-iphone-remote/archive/refs/heads/main.zip) and unpack it. In Terminal type `cd `, drag the extracted folder into Terminal and press Return. Or clone it using Git.

```bash
git clone https://github.com/dariuspebusss/esp32-iphone-remote.git
cd esp32-iphone-remote
```

From the project directory run these two commands. You can also open the two `.command` files in Finder if macOS permits.

```bash
bash Install.command
bash Remote.command
```

Choose **Demo → Connect**. Click the middle of the pad. A simulated tap appears. Drag upwards and try the text field. Demo simulates the firmware protocol and never opens a physical board. Press Esc to close. Installation needs internet access.

### 2 · Prepare the board once

**Already have E32 Touch XR v2? Skip flashing.** Flashing replaces the board program and can disturb an existing dual-boot setup. For a new, dedicated N16R8, connect only its COM port, close serial monitors and run

```bash
bash Flash.command
```

The script checks for one CH343, downloads the pinned build tools and compiles locally. Allow several GB of disk space. Verify the printed port and type `FLASH` only for the intended new board. A bridge ID alone cannot confirm the memory or board type. See [firmware settings and alternatives](docs/FIRMWARE.md).

### 3 · Pair and test

1. On the phone open **Settings → Accessibility → Zoom**. Enable Zoom and return to normal **1×** magnification. This refers to Accessibility Zoom. Keep Display Zoom at its standard setting. Leave AssistiveTouch off for the reference configuration.
2. Open **Settings → Bluetooth → E32 Touch XR** and pair. This Bluetooth name is also used for the SE. There is no mouse cursor.
3. Open an empty local note and focus its body. In the Mac app select **Control only**, select the correct profile, and click **Connect**. Verify that only the intended phone is paired to the powered board. Enable live input. Enter `Hello E32` and click **Type text**. The app does not append Return.
4. Watch the phone. For a touch check, try a short upward drag on a harmless scrollable page. If the keyboard works but touch does not, check Zoom and the [diagnostic guide](docs/TROUBLESHOOTING.md).
5. Disconnect before switching modes. Keep one controller per board. You can now add [USB snapshots or AirPlay](docs/SCREEN.md).

| Mode | Screen source | How to use it |
|---|---|---|
| Demo | Simulated pad | No hardware. Useful for testing coordinates and scripts. |
| Control only | Watch the physical phone | The pad represents the full portrait display. |
| USB snapshots | Trusted USB connection to the Mac | Refresh on demand. A new picture follows each action. Stale images expire after four seconds. |
| AirPlay | Local UxPlay receiver, optional install | See the latest decoded frame. Connect via Control Centre. A stale stream disables input after one second. |

**Profiles** · `se` uses 320 × 568 points. `xr` uses 414 × 896. `12` uses 390 × 844. Type another size like `393x852` in the Profile box for another model. The reference method was used on SE first generation with iOS 15.8.8 and XR with iOS 18.4.1. The iPhone 12 entry is a geometry preset. Treat other model and iOS combinations as unverified. For each device verify touch alignment before using coordinates.

### 4 · Your first automation

Close the GUI before opening the same board in Python. From the project root run

```bash
.venv/bin/python -m examples.first_run
.venv/bin/python -m e32 --profile xr tap 207 448
.venv/bin/python -m e32 ports
```

The first two commands simulate input. The third lists compatible ports. To type in a blank local note, focus that note first and run `.venv/bin/python -m examples.first_run --live --profile se`. Confirm the prompt on the Mac. For ongoing work, [keep a single connection open](docs/AUTOMATION.md).

### Boundaries and verification

- The app verifies BLE state and report counts. **Only the phone screen can confirm the result.** The USB device and the BLE peer are independent. Verify that both belong to the same phone.
- The US keyboard supports 95 printable ASCII characters. Emoji, accented letters and general Unicode require a different input path. Home, switcher and lock depend on how iOS handles consumer keys.
- Use only authorized devices and content. Screen sharing and captures can expose private content or trigger app notifications. This app makes no promises about silent capture. The GUI has no cloud service or recording archive.
- [Verification](docs/VERIFY.md) lists the automated checks, what they cover and the hands-on checklist. [AGENTS.md](AGENTS.md) explains how to extend the project without guessing coordinates or replaying uncertain actions.

### Source and credits

The [TouchXR firmware](firmware/TouchXR/TouchXR.ino) is an adaptation of [chenshaorong0118’s HID multitouch work](https://github.com/chenshaorong0118/ios-ble-hid-multitouch). Its copyright notice and [GPL-3.0-or-later license](firmware/TouchXR/LICENSE.md) are included. The Mac application communicates over serial. No separate license grant is specified here for the host application or documentation. External tools are installed from their own distributions. See [components](docs/FIRMWARE.md#components).
