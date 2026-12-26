# Troubleshooting in order

Close the GUI before using the live serial CLI. Keep the phone unlocked on a harmless screen and the board in portrait mode.

| Symptom | First check | Next check |
|---|---|---|
| Install stops before pip | `python3.13 -c 'import tkinter'` | Install the macOS Python 3.13 package with Tk. Run from an unpacked, writable directory. |
| No port appears | `.venv/bin/python -m e32 ports` | Use a known data cable and COM. Check System Information → USB for CH343, `1a86:55d3`. Other bridges require a reviewed adapter. |
| COM busy | Close any GUI, Arduino serial monitor or script holding the port | Replug only that board and wait for BLE to reconnect. |
| USB port appears but no E32 Bluetooth entry | Verify the board actually runs Touch v2 | Check whether it reconnected to another phone. Temporarily disconnect the other phone. |
| Board paired but status fails | `.venv/bin/python -m e32 --live --profile se status` | With the app closed, inspect `s` via serial monitor at 115200. Re-pair only this accessory if iOS cached an earlier descriptor. |
| Keys work but tapping fails | Settings → Accessibility → Zoom on at 1× | Check portrait and Display Zoom, confirm MTU ≥34 and `touch=1`. No mouse cursor is expected. |
| Wrong symbols or missing software keyboard | Check the physical keyboard layout in iOS | Use US layout. iOS may hide the software keyboard when hardware is connected. Disconnect the accessory to type manually. |
| Touch lands off target | Compare the phone and displayed preview at the top and bottom | Use points, not pixels. Check for letterboxing, rotation, app layout changes or active magnification. |
| USB capture fails | Confirm one trusted, unlocked iPhone, the right profile and developer services | Prepare the developer image after a restart. Check support for the exact iOS version in pymobiledevice3. |
| AirPlay receiver missing | Run `.venv/bin/python -m examples.receiver_check` | Check local network access, Wi-Fi isolation and multicast discovery. Stop other receivers. Reopen AirPlay. |
| AirPlay pauses | Check mirroring on the phone and the temporary receiver name | Refresh the screen manually. Reconnect if the stream ended. No input is accepted on a stale picture. |
| Counter mismatch, timeout or lost connection | Stop and inspect the physical phone | A previous command may have succeeded. Confirm the result before reconnecting. |
| Firmware upload times out | Confirm the COM port, boot mode and board variant | Follow the board vendor's download-mode steps. Do not erase a working board to debug Bluetooth. |

## Safe reset

Esc closes the interface. An action already delivered to the board can still finish. For immediate physical isolation unplug the ESP32. Stop Screen Mirroring on iOS. To remove the Bluetooth relationship use **Forget This Device** on the correct accessory. The host does not change Zoom back for you. Restore it manually if you changed it just for this project.

Builds and installed dependencies are disposable. The project creates `.venv`, `.tools` and optionally `.airplay` inside the checkout. The default GStreamer prefix is `.tools/gst`. If you chose an external prefix, check whether other projects share it before removal. Reinstall after moving the project. Preserve any changes to source, your own scripts and any intentional captures separately.
