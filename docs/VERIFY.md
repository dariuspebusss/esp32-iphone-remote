# Verification checklist

## Repeatable checks

From the repository root on a Mac with Python 3.13 and Tk, run

```bash
bash Install.command
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m examples.first_run
.venv/bin/python -m examples.gui_check
bash firmware.sh build
```

The installation checks dependencies and runs the offline suite. The GUI smoke test requires a desktop session. Firmware compilation downloads dependencies on a fresh machine. It does not open a board. See [AirPlay](SCREEN.md#airplay) and [OCR](AUTOMATION.md#local-text-recognition) for optional component tests.

| Area | Evidence from the reference Mac | Still verify locally |
|---|---|---|
| Firmware | Compiled Arduino ESP32 3.3.12 and NimBLE 2.6.1 for ESP32-S3. Report map measured at 400 bytes. | Flash, pairing and board pins on your exact hardware. |
| Input | Simulated ACKs, partial serial replies through a pseudo-terminal, counter faults, bounds, keyboard and gestures. | Actual device response, language and focus. |
| UI | Hidden Tk demo session tested tap, typing and disconnect. | Window layout, manual control and physical target. |
| USB | Mocked iOS 15 lockdown and iOS 18 userspace tunnel paths, geometry checks, in-memory PNG decoding. | Trust, developer image, iOS compatibility and physical USB frame latency. |
| AirPlay | UxPlay compiled and loaded. Three synthetic GStreamer frames decoded. Tested frame bounds, cropping and freshness. | Wi-Fi discovery, password entry, live mirroring and latency. |
| Text detection | Apple Vision compiled. One synthetic label recognized. Duplicate and low-confidence detections rejected. | Actual font, language, contrast, animations and UI meaning. |

The portable release was checked offline. Earlier use of the method on SE and XR does not replace end-to-end testing of a new installation.

## First physical session

- [ ] Pair one BLE phone in portrait at Accessibility Zoom 1×. Check the only powered board and selected COM port.
- [ ] Read live status, confirm all subscriptions and verify the phone before input.
- [ ] Focus a disposable, empty local note. Type `Hello E32` once. Check capitalization, spacing and absence of an extra Return.
- [ ] Test a gentle swipe on a scrollable Settings page. Verify direction. Return to a known safe screen manually.
- [ ] With USB, verify the correct phone and full display. Let a snapshot expire and confirm the GUI waits for refresh.
- [ ] With AirPlay, verify the expected display and matching phone. End mirroring and confirm stale input is blocked.
- [ ] Disconnect, stop mirroring, close the app and unplug the board when finished.

For performance comparisons, measure serial ACK latency and time to the first visibly correct frame separately. Use the same phone, screen, content and power state. Report median and 95th percentile across repeated safe observations. A simulator cannot establish an on-device speed claim.
