"""Draws the dog on the board and reports what the board answers.

Needs: pip install pyserial
Run:   python tools/showdog.py       (or add the port name)
"""
import time

import serial
from serial.tools import list_ports

from show import DOG, find_port, send_lines   # tools/show.py

for p in list_ports.comports():
    print("Port:", p.device, p.vid, p.description)
port = find_port()
print("Using", port)
with serial.Serial(port, 115200, timeout=3) as board:
    time.sleep(1)                  # let the USB link settle
    board.write(b"\n")             # ends any half-sent line
    print("Board said:", board.readline())
    send_lines(board, DOG)
print("Finished")
