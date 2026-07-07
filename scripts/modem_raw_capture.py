#!/usr/bin/env python3
"""Dump raw bytes from the modem UART for a fixed duration.

For diagnosing baud-rate / framing problems and catching the module's boot
banner (RDY / +CFUN: 1 / +CPIN: READY / SMS Ready), which prints when the
module powers on IF the baud is fixed (with auto-baud the banner is suppressed).
Shows raw bytes without trying to parse AT responses.

Usage:  ./modem_raw_capture.py --baud 57600 --seconds 30
        ./modem_raw_capture.py --baud 115200 --seconds 20   # try other bauds

Needs pyserial:  pip install pyserial
"""
from __future__ import annotations

import argparse
import time

import serial


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", default="/dev/serial0")
    p.add_argument("--baud", type=int, default=57600)
    p.add_argument("--seconds", type=float, default=20.0)
    args = p.parse_args()

    with serial.Serial(args.port, args.baud, timeout=0.2) as ser:
        deadline = time.time() + args.seconds
        total = b""
        while time.time() < deadline:
            chunk = ser.read(ser.in_waiting or 1)
            if chunk:
                total += chunk
                print(repr(chunk))
        print("=== total bytes:", len(total), "===")
        print(repr(total))
        if not total:
            print("(nothing received - wrong baud? module off? on the mini-UART "
                  "instead of ttyAMA0? try a different --baud)")


if __name__ == "__main__":
    main()
