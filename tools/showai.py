"""OpenAI writes simple shape commands and the board draws them, like the dog.

Needs: pip install pyserial   (no openai package needed)
Run:   python tools/showai.py            (keeps asking)
       python tools/showai.py "a cat"    (draws once)
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

import serial

import jingle                    # tools/jingle.py

from show import RULES, find_port, load_key, send_lines   # tools/show.py

MODEL = os.environ.get("OPENAI_MODEL", "gpt-6-luna")


def ask(subject):
    body = {"model": MODEL, "instructions": RULES, "input": subject}
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses", data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=90) as reply:
            answer = json.load(reply)
    except urllib.error.HTTPError as error:
        raise RuntimeError("OpenAI said no: " + re.sub(r"sk-\S+", "sk-...", error.read().decode()))
    text = "".join(part.get("text", "")
                   for item in answer.get("output", []) if item.get("type") == "message"
                   for part in item.get("content", []))
    return text.splitlines()[:60]


def connect():
    """Opens the board and checks that it answers. Waits until it does."""
    warned = False
    while True:
        board = None
        try:
            board = serial.Serial(find_port(), 115200, timeout=3)
            time.sleep(1)            # let the USB link settle
            board.reset_input_buffer()
            board.write(b"\n")       # the check: the board answers NO to an empty line
            if board.readline().strip() in (b"NO", b"OK"):
                print("Board check: OK")
                return board
        except (OSError, SystemExit):    # unplugged: the port is gone for a moment
            pass
        if board:
            board.close()
        if not warned:
            print("The board is not answering. Unplug it and plug it back in.")
            print("Waiting for it... (Ctrl+C to quit)")
            warned = True
        time.sleep(2)


def play(words):
    """A chime and the words, through the Mac's speaker (the board has none)."""
    if sys.platform != "darwin":
        return
    if "jingle" in words.lower() or "gingle" in words.lower():
        subprocess.Popen(["afplay", jingle.make()])
    else:
        subprocess.Popen(["sh", "-c", 'afplay /System/Library/Sounds/Glass.aiff; say -- "$1"',
                          "sh", words])     # does not wait, so drawing carries on


def draw(subject):
    connect().close()                # check first, so no request is wasted
    print("Asking OpenAI to draw:", subject)
    lines = ask(subject)
    print("Got", len(lines), "drawing commands. Sending...")
    while True:
        with connect() as board:
            try:
                if send_lines(board, lines):
                    break
            except OSError:
                print("Lost the connection.")
        print("Trying the same picture again.")
    play(subject)
    print("Finished")


if __name__ == "__main__":
    first = " ".join(sys.argv[1:])
    sys.argv = sys.argv[:1]          # so the words are not taken as a port name
    load_key()
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("No key. Put it in display/key.txt")
    if first:
        draw(first)
    else:
        while True:
            subject = input("What do you want to display? (Enter to quit) ").strip()
            if not subject:
                break
            try:
                draw(subject)
            except (Exception, SystemExit) as error:   # keep asking after a problem
                print("Could not do that:", error)
