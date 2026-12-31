"""One prompt: what do you want to display?

Built in (no OpenAI needed): tree, snowman, dog, blinking lights, snow, clear.
Anything else is drawn by OpenAI; start with "photo" for a full picture.
Needs: pip install openai pyserial pillow
Run:   python tools/show.py          (or add the port name)
"""
import os
import re
import sys

import serial
from serial.tools import list_ports

LIGHTS = [(127, 160), (113, 128), (103, 192), (138, 224), (88, 240)]

TREE = """CLEAR 0
COLOR 1
TEXT 32 Merry Christmas
COLOR 6
RECT 115 240 10 50
COLOR 8
RECT 0 288 236 30
COLOR 7
TRI 70 120 170 256 160 256
TRI 85 120 155 208 128 208
TRI 88 120 152 176 96 176
COLOR 5
TRI 110 120 130 85 103 85
TRI 110 120 130 96 80 96""".splitlines() + [f"CIRCLE {x} {y} 3" for x, y in LIGHTS]

SNOWMAN = """CLEAR 4
COLOR 1
TEXT 30 Let it snow
RECT 0 280 240 40
CIRCLE 120 240 45
CIRCLE 120 172 32
CIRCLE 120 122 22
COLOR 0
CIRCLE 112 116 3
CIRCLE 128 116 3
CIRCLE 120 165 3
CIRCLE 120 182 3
RECT 98 98 44 5
RECT 108 72 24 28
COLOR 6
TRI 120 146 120 122 127 132""".splitlines()

DOG = """CLEAR 4
COLOR 1
TEXT 30 Woof!
COLOR 7
RECT 0 280 240 40
COLOR 9
CIRCLE 120 235 50
CIRCLE 90 276 16
CIRCLE 150 276 16
CIRCLE 120 135 60
COLOR 8
CIRCLE 60 105 22
CIRCLE 52 128 22
CIRCLE 48 150 18
CIRCLE 180 105 22
CIRCLE 188 128 22
CIRCLE 192 150 18
COLOR 1
CIRCLE 120 164 32
CIRCLE 98 118 12
CIRCLE 142 118 12
COLOR 0
CIRCLE 100 120 6
CIRCLE 140 120 6
CIRCLE 120 150 11
RECT 119 158 3 20
RECT 104 176 33 3
COLOR 2
CIRCLE 120 188 8""".splitlines()

RULES = """Draw the requested picture on a screen 240 wide and 320 tall.
(0, 0) is the top left. Reply with commands only, one per line:
CLEAR c                  fill the screen with color c (always first)
COLOR c                  color for the shapes that follow
RECT x y width height
CIRCLE x y radius
TRI x1 x2 x3 y1 y2 y3    note: all x values, then all y values
TEXT y words             centered, at most 20 characters
BLINK x y radius c1 c2   a dot that flashes between two colors, up to 30
SNOW n                   n falling flakes, up to 40
MOVE x y radius c dx dy  a ball that moves and bounces off the edges, up to 6;
                         radius 1 to 20, dx and dy -15 to 15 pixels per step.
                         Put MOVE lines after the background shapes.
Colors: 0 black, 1 white, 2 red, 3 green, 4 blue, 5 yellow, 6 orange,
7 dark green, 8 dark red, 9 brown.
Every shape must fit on the screen. Use whole numbers and at most 60 lines."""

KNOWN = set("a an the with and show me christmas tree snowman blink blinking "
            "lights light snow snowing falling clear stop dog puppy".split())


def built_in(request):
    """Commands for a built-in request, or None if OpenAI is needed."""
    words = set(re.findall(r"[a-z]+", request.lower()))
    if not words or words - KNOWN:
        return None
    if words & {"clear", "stop"}:
        return ["CLEAR 0"]
    lines = []
    lights = words & {"blink", "blinking", "lights", "light"}
    dog = words & {"dog", "puppy"}
    if dog:
        lines += DOG
    elif "tree" in words or (lights and "snowman" not in words):
        lines += TREE
    elif "snowman" in words:
        lines += SNOWMAN
    if lights:
        spots = LIGHTS if "snowman" not in words and not dog else [(30, 60), (70, 40), (170, 40), (210, 60)]
        lines += [f"BLINK {x} {y} 4 {2 + i % 2 * 3} 1" for i, (x, y) in enumerate(spots)]
    if words & {"snow", "snowing"}:
        lines.append("SNOW 30")
    return lines or None


def ask_openai(request):
    from openai import OpenAI
    reply = OpenAI().responses.create(
        model=os.environ["OPENAI_MODEL"], instructions=RULES, input=request
    )
    return reply.output_text.splitlines()[:60]


def send_lines(board, lines):
    board.reset_input_buffer()
    for line in lines:
        line = line.strip()
        if not line or len(line) > 60 or not line.isascii():
            continue
        board.write((line + "\n").encode())
        answer = board.readline().strip()   # wait until it is drawn
        if answer == b"NO":
            print("skipped:", line)
        elif answer != b"OK":
            print("No answer from the board. Check the port and cable.")
            return False
    return True


def find_port():
    if len(sys.argv) > 1:
        return sys.argv[1]
    for port in list_ports.comports():
        if port.vid == 0x0483:   # STMicroelectronics (the ST-LINK)
            return port.device
    sys.exit("Board not found. Plug it in, or give the port name.")


def load_key():
    """Uses the key in display/key.txt unless OPENAI_API_KEY is already set."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "key.txt")
    if not os.environ.get("OPENAI_API_KEY") and os.path.exists(path):
        with open(path, encoding="utf-8-sig") as f:
            key = "".join(f.read().split())   # a pasted key may wrap
        if key:
            os.environ["OPENAI_API_KEY"] = key


def main():
    load_key()
    board = serial.Serial(find_port(), 115200, timeout=3)
    while True:
        request = input("What do you want to display? (Enter to quit) ").strip()
        if not request:
            break
        try:
            if request.lower().startswith("photo "):
                import picture   # tools/picture.py
                from openai import OpenAI
                import base64
                result = OpenAI().images.generate(
                    model=picture.MODEL, prompt=request[6:], size="1024x1536")
                png = base64.b64decode(result.data[0].b64_json)
                if not picture.send(board, picture.to_screen_bytes(png)):
                    print("The board stopped answering. Press its reset button.")
            else:
                send_lines(board, built_in(request) or ask_openai(request))
        except Exception as error:
            print("Could not do that:", error)


if __name__ == "__main__":
    main()
