"""Jingle Bells (1857, public domain) as simple beeps in a WAV file."""
import math
import os
import struct
import tempfile
import wave

NOTES = {"C": 523.25, "D": 587.33, "E": 659.25, "F": 698.46, "G": 783.99}
START = "E1 E1 E2 E1 E1 E2 E1 G1 C1.5 D.5 E4 F1 F1 F1.5 F.5 F1 E1 E1 E.5 E.5 "
TUNE = START + "E1 D1 D1 E1 D2 G2 " + START + "G1 G1 F1 D1 C4"
BEAT, RATE = 0.25, 22050


def make():
    """Writes the tune to a temporary WAV file and returns its path."""
    sound = bytearray()
    for note in TUNE.split():
        count = int(RATE * BEAT * float(note[1:]))
        for i in range(count):
            fade = min(1.0, i / 200, (count - i) / 1200)   # no clicks between notes
            value = math.sin(2 * math.pi * NOTES[note[0]] * i / RATE)
            sound += struct.pack("<h", int(12000 * fade * value))
    path = os.path.join(tempfile.gettempdir(), "jingle.wav")
    with wave.open(path, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(bytes(sound))
    return path
