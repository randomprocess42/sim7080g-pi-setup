#!/usr/bin/env python3
"""Send AT commands to a SIM7080G HAT over the Raspberry Pi GPIO UART.

A plain request/response helper for poking the modem by hand or from scripts.
Only one AT session should be open at a time (PPP and AT can't share the UART).

Usage:
    ./modem_at.py "AT"
    ./modem_at.py "AT+CPIN?" "AT+CSQ" "AT+CEREG?"
    ./modem_at.py --baud 57600 --timeout 15 'AT+CBANDCFG="CAT-M",28'

Needs pyserial:  pip install pyserial
"""
from __future__ import annotations

import argparse
import sys
import time

import serial

# 57600 was the reliable rate on this HAT over the PL011 (ttyAMA0) - NOT the
# commonly-cited 115200. Lock it once with AT+IPR=57600 and it persists.
DEFAULT_PORT = "/dev/serial0"
DEFAULT_BAUD = 57600


def send_command(ser: serial.Serial, command: str, timeout: float) -> str:
    ser.reset_input_buffer()
    ser.write((command + "\r\n").encode())
    deadline = time.time() + timeout
    buf = b""
    while time.time() < deadline:
        chunk = ser.read(ser.in_waiting or 1)
        if chunk:
            buf += chunk
            if b"OK\r\n" in buf or b"ERROR\r\n" in buf:
                time.sleep(0.15)
                buf += ser.read(ser.in_waiting or 0)
                break
        else:
            time.sleep(0.05)
    return buf.decode(errors="replace")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("commands", nargs="+", help="AT commands to send, in order")
    p.add_argument("--port", default=DEFAULT_PORT)
    p.add_argument("--baud", type=int, default=DEFAULT_BAUD)
    p.add_argument("--timeout", type=float, default=5.0, help="seconds to wait per command")
    args = p.parse_args()

    try:
        with serial.Serial(args.port, args.baud, timeout=0.2) as ser:
            for cmd in args.commands:
                print(f">>> {cmd}")
                print(send_command(ser, cmd, args.timeout).strip() or "(no response)")
                print("---")
    except serial.SerialException as exc:
        print(f"serial error: {exc}", file=sys.stderr)
        print("hint: is /dev/serial0 -> ttyAMA0 (BT disabled)? is anything else "
              "using the port (lsof /dev/serial0)? is the module powered on?",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
