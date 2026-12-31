"""Makes one AI picture and shows it on the board. Uses the key in display/key.txt.

Needs: pip install pyserial pillow   (no openai package needed)
Run:   python tools/showphoto.py ["what to draw"]   (no words: resends the last picture)
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request

import serial

from picture import MODEL, send, to_screen_bytes   # tools/picture.py
from show import find_port, load_key               # tools/show.py


def make_picture(prompt):
    body = json.dumps({"model": MODEL, "prompt": prompt, "size": "1024x1536"}).encode()
    request = urllib.request.Request(
        "https://api.openai.com/v1/images/generations", data=body,
        headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as reply:
            return base64.b64decode(json.load(reply)["data"][0]["b64_json"])
    except urllib.error.HTTPError as error:
        text = error.read().decode(errors="replace")
        sys.exit(f"OpenAI error {error.code}: " + re.sub(r"sk-[\w*-]+", "[key]", text))


subject = sys.argv[1] if len(sys.argv) > 1 else ""
sys.argv = sys.argv[:1]          # so the subject is not taken as a port name
saved = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "last_picture.png")
reuse = not subject and os.path.exists(saved)
if not reuse:
    load_key()
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("No key. Put it in display/key.txt")
# Open the board first, so a cable problem costs nothing.
port = find_port()
with serial.Serial(port, 115200, timeout=5) as board:
    if reuse:
        print("Sending the saved picture again (no new OpenAI request)")
        with open(saved, "rb") as f:
            png = f.read()
    else:
        subject = subject or "a golden retriever puppy"
        print("Asking OpenAI for:", subject)
        png = make_picture(subject + ". Simple bold shapes, clear on a very small screen.")
        with open(saved, "wb") as f:
            f.write(png)
    print("Sending to the board...")
    print("Done" if send(board, to_screen_bytes(png)) else "Press reset on the board, then run again.")
