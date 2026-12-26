"""Check the real GStreamer path using synthetic frames. No network receiver."""
import subprocess

from e32.screen import BASE, GST, decode, frames, gst_env


def main():
    env = gst_env()
    subprocess.run([BASE / "build/uxplay", "-h"], env=env, check=True,
                   stdout=subprocess.DEVNULL, timeout=30)
    for plugin in ("avdec_h264", "h264parse", "fdsink", "y4menc"):
        subprocess.run([GST / "bin/gst-inspect-1.0", plugin], env=env, check=True,
                       stdout=subprocess.DEVNULL, timeout=120)
    cmd = [GST / "bin/gst-launch-1.0", "-q", "videotestsrc", "num-buffers=3", "!",
           "video/x-raw,format=I420,width=320,height=568", "!", "y4menc", "!", "fdsink", "fd=1"]
    from io import BytesIO
    raw = subprocess.check_output(cmd, env=env, timeout=30)
    sizes = [decode(packet, "se").size for packet in frames(BytesIO(raw))]
    if sizes != [(320, 568)] * 3:
        raise RuntimeError("Unexpected receiver output")
    print("UxPlay loaded. All three synthetic GStreamer frames decoded.")


if __name__ == "__main__":
    main()
