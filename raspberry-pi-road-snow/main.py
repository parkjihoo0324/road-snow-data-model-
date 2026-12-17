"""Pi 4 camera classification with automatic Arduino USB serial reconnect."""
import argparse
import time

import serial
from serial.tools import list_ports

from vision import Camera, Classifier

ARDUINO_VIDS = {0x2341, 0x2A03, 0x1A86, 0x10C4, 0x0403}


def find_port(requested):
    if requested != "auto":
        return requested
    ports = list(list_ports.comports())
    recognized = [p for p in ports if p.vid in ARDUINO_VIDS or "arduino" in (p.description or "").lower()]
    candidates = recognized or [p for p in ports if p.device.startswith(("/dev/ttyACM", "/dev/ttyUSB"))]
    if len(candidates) != 1:
        names = ", ".join(p.device for p in candidates) or "none"
        raise RuntimeError(f"Cannot select one Arduino port ({names}); specify --port /dev/ttyACM0")
    return candidates[0].device


def run_session(args, classifier):
    port = find_port(args.port)
    print(f"Opening {port} at 9600 baud", flush=True)
    with serial.Serial(port, 9600, timeout=1, write_timeout=2) as link:
        camera = None
        try:
            # Opening USB serial resets many Arduino boards.
            time.sleep(2)
            link.write(b"U\n")
            camera = Camera(args.camera, args.index)
            candidate, count, sent, previous, last_send = "U", 0, "U", "U", time.monotonic()
            while True:
                result, snow, clear = classifier.classify(camera.read())
                if result == "U":
                    candidate, count, sent = "U", 0, "U"
                else:
                    count = count + 1 if result == candidate else 1
                    candidate = result
                    if count >= 3:
                        sent = result
                    elif result != sent:
                        sent = "U"
                now = time.monotonic()
                if sent != previous or now - last_send >= 1:
                    link.write((sent + "\n").encode("ascii"))
                    previous, last_send = sent, now
                print(f"{sent} snow={snow:.1%} no_snow={clear:.1%}", flush=True)
                time.sleep(0.5)
        finally:
            try:
                link.write(b"U\n")
            except (OSError, serial.SerialException):
                pass
            if camera is not None:
                camera.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera", choices=["usb", "csi"], default="usb")
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--port", default="auto")
    args = parser.parse_args()
    classifier = Classifier()
    try:
        while True:
            try:
                run_session(args, classifier)
            except (OSError, RuntimeError, serial.SerialException) as exc:
                print(f"Connection unavailable: {exc}; retrying in 5 seconds", flush=True)
                time.sleep(5)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
