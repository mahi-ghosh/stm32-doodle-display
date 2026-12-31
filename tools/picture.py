"""Type anything; OpenAI makes a picture and the board shows it.

Needs: pip install openai pyserial pillow, plus OPENAI_API_KEY set.
Run:  python tools/picture.py PORT
"""
import base64
import io
import os
import sys
import time

import serial
from PIL import Image, ImageOps

MODEL = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")


def to_screen_bytes(png):
    """Crop and shrink to 240x320, then pack each pixel into 2 bytes (RGB565)."""
    image = Image.open(io.BytesIO(png)).convert("RGB")
    image = ImageOps.fit(image, (240, 320))
    out = bytearray()
    raw = image.tobytes()
    for i in range(0, len(raw), 3):
        r, g, b = raw[i:i + 3]
        p = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
        out += p.to_bytes(2, "little")
    return bytes(out)


def send(board, data):
    time.sleep(1)                       # let the USB link settle
    board.write(b"\n")                  # end any half-received line first
    board.readline()
    board.reset_input_buffer()
    board.write(b"IMAGE\n")
    reply = board.readline()
    if reply.strip() != b"OK":
        print("Board did not accept the picture. It said:", reply)
        return False
    for row, start in enumerate(range(0, len(data), 480)):   # one screen row at a time
        line = data[start:start + 480]
        if row % 32 == 0:
            print("  row", row + 1, "of 320", flush=True)
        for i in range(0, 480, 32):    # the board answers every piece
            board.write(line[i:i + 32])
            ack = board.read(1)
            if ack != b"K":
                print("Stopped at row", row + 1, "of 320, byte", i, ". Board said:", ack)
                return False
    return True


def main():
    from openai import OpenAI
    if len(sys.argv) != 2:
        sys.exit("usage: python tools/picture.py PORT")
    ai = OpenAI()
    board = serial.Serial(sys.argv[1], 115200, timeout=3)
    while True:
        request = input("Show what? (Enter to quit) ").strip()
        if not request:
            break
        result = ai.images.generate(
            model=MODEL,
            prompt=request + ". Simple bold shapes, clear on a very small screen.",
            size="1024x1536",
        )
        png = base64.b64decode(result.data[0].b64_json)
        if not send(board, to_screen_bytes(png)):
            print("The board stopped answering. Press its reset button and retry.")


if __name__ == "__main__":
    main()
