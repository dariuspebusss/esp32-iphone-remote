# Board and firmware

[Back to the quick start](../README.md) · [TouchXR source](../firmware/TouchXR/TouchXR.ino)

## Wiring and identification

Use the ESP32-S3 N16R8 board with two Type-C ports, one marked COM. The host talks to a CH343 USB-to-serial bridge through COM at 115200 baud, 8N1. The native USB socket is unused. On the Mac, run `.venv/bin/python -m e32 ports` before and after plugging in. The new path is the serial port. A data cable, power and permission to open the port are needed. An illuminated power LED alone proves none of the data path.

The host deliberately lists only `/dev/cu.*` ports with VID/PID `1a86:55d3`. That identifies the bridge, not the board or BLE destination. For a different clone, confirm its schematic, bridge chip, memory, USB settings and GPIO assignments before adding its verified ID to `e32/serial.py`. The firmware clears the programmable RGB LED on GPIO 48. A fixed power LED may remain on.

## Reproducible build

Install Xcode Command Line Tools if needed. The scripts use the Espressif package index, download Arduino CLI 1.6.1 and compare its archive against the published SHA-256 list. The Arduino libraries, core, downloaded packages and binaries live under `.tools/`. Arduino may also use its normal macOS build cache. Downloads and extraction can require around 8 GB or more.

```bash
bash firmware.sh build
.venv/bin/python -m e32 ports
```

A successful build creates `.tools/output/TouchXR.ino.bin`, bootloader and partition files. For a **new dedicated board**, close the app and serial monitors first. The next command uploads a complete Arduino build. Replace the sample path with your port, then type `FLASH` only after verifying it.

```bash
bash firmware.sh flash /dev/cu.YOUR_BOARD
```

For the one-command version use `bash Flash.command` with only one board connected. The scripts never erase the entire flash explicitly. They can still overwrite partitions, boot selection and stored configuration. Keep a restorable backup of any programmed board and use its own firmware switching procedure if applicable. These scripts do not manage dual boot.

## Manual Arduino IDE alternative

Follow [Espressif's installation guide](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html). In Boards Manager install **esp32 by Espressif Systems 3.3.12**. In Library Manager install **NimBLE-Arduino 2.6.1**. Open `firmware/TouchXR/TouchXR.ino`. The board identifier used in [firmware.sh](../firmware.sh) is authoritative. A locally installed Git checkout may have a different vendor prefix.

| Option | Value |
|---|---|
| Board | ESP32S3 Dev Module |
| USB mode | Hardware CDC and JTAG, `USBMode=default` |
| USB CDC on boot | Disabled, `CDCOnBoot=default` |
| Flash | DIO, 16 MB |
| Partitions | `app3M_fat9M_16MB` |
| PSRAM | OPI |
| Serial | 115200, COM |

Compile first. Select the verified board port for upload. If the board cannot enter download mode, follow the board maker's BOOT and RESET instructions. Close the serial monitor before opening the GUI. No Wi-Fi key, private header or iOS signing certificate is needed by the sketch.

## What changes in Touch v2

The firmware keeps the upstream testing PnP ID. Treat it as a development accessory. The BLE device advertises as **E32 Touch XR**. The report map combines a 31-byte five-contact digitizer report (ID 1), two-byte consumer controls (ID 2) and a keyboard (ID 3). The project uses absolute touch and keyboard concurrently over one encrypted BLE link. Touch operation in this setup relies on the iPhone Accessibility Zoom feature being on at normal magnification. This is an empirical configuration, not an Apple compatibility guarantee.

The sketch supports bonding with Just Works. It cannot prove which iPhone is on the other end of the BLE link. Pair privately, power one board at a time and verify the target on every connection. A client with physical serial access can issue input. Unplug the board or forget the pairing when retiring it. The Mac app does not set a Wi-Fi password on the ESP32 or expose remote input over the network.

## Components

- [iHIDCore multitouch](https://github.com/chenshaorong0118/ios-ble-hid-multitouch) by chenshaorong0118, the basis for TouchXR. This tree preserves the [firmware license](../firmware/TouchXR/LICENSE.md) and source attribution. The local variant adds the keyboard, status protocol, encrypted link checks, consumer controls and board-specific changes.
- [Arduino CLI](https://github.com/arduino/arduino-cli/releases/tag/v1.6.1), [Arduino ESP32](https://github.com/espressif/arduino-esp32) and [NimBLE-Arduino](https://github.com/h2zero/NimBLE-Arduino) are installed by the firmware build.
- [pymobiledevice3](https://github.com/doronz88/pymobiledevice3), [pySerial](https://github.com/pyserial/pyserial), [Pillow](https://python-pillow.org/), [NumPy](https://numpy.org/) and [OpenCV](https://opencv.org/) are installed in the Mac virtual environment.
- [UxPlay](https://github.com/FDH2/UxPlay/tree/v1.73.7) and [GStreamer](https://gstreamer.freedesktop.org/) are optional local builds or dependencies for mirroring. Each external project retains its own terms.
