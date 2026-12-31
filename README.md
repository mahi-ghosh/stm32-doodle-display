# stm32-doodle-display

Type what you want to see, and an STM32 board draws it on its LCD.

A Python script on your computer takes your request and sends it to the board over USB. After a brief wait, the graphics appear on the 240x320 screen. Some drawings are built in, such as a Christmas tree, a snowman and a dog. Anything else is created with the OpenAI API.

**Status:** runs on a real STM32F429I-DISC1 board.

## How it works

1. You run a Python script and type a request, such as `snowman` or `a house with a red roof`.
2. The script uses a built-in drawing or asks OpenAI for one.
3. It sends the result over USB as short drawing commands (`CIRCLE 120 240 45`) or as a full picture.
4. The firmware on the board draws it, and animates any snow, blinking lights or moving balls.

## What you need

- An **STM32F429I-DISC1** board. The older board without "-1" has no USB serial port, so it will not work.
- A USB data cable, connected to the board's ST-LINK USB port
- Python 3
- [PlatformIO](https://platformio.org/), to put the firmware on the board
- An OpenAI API key, only for drawings that are not built in. Calls are billed to your account.

## Setup

### 1. Upload the firmware (only once)

Connect the board, open this folder in PlatformIO and click **Upload**. The screen shows "Ready" when the firmware is running.

### 2. Install the Python packages

```
pip install pyserial pillow openai
```

### 3. Add your OpenAI key (optional)

Create a file named `key.txt` in the top folder of this project, next to this README, and paste your key into it. Git ignores this file. Never share it or commit it.

You can set the `OPENAI_API_KEY` environment variable instead.

## Run it

Run these from the top folder of the project.

**Built-in drawings, no key needed:**

```
python tools/show.py
```

Type a request at the prompt, and press Enter on an empty line to quit.

**Draw anything using shapes:**

```
python tools/showai.py "a cat"
```

Leave out the words to be asked for one request after another. On a Mac, it also plays a sound.

**Show a full picture:**

```
python tools/showphoto.py "a puppy in a hat"
```

Leave out the words to send the last picture again without a new OpenAI request.

### Requests to try in `show.py`

| Type this | You get | Needs OpenAI |
| --- | --- | --- |
| `tree` | Christmas tree | No |
| `snowman` | Snowman | No |
| `dog` | Dog | No |
| `blinking lights` | Tree with blinking lights | No |
| `tree with blinking lights and snow` | Both animations | No |
| `snow` | Snow over the current picture | No |
| `clear` | Blank screen | No |
| `a house with a red roof` | Shapes chosen by OpenAI | Yes, and `OPENAI_MODEL` |
| `photo a puppy in a hat` | A full picture | Yes |

In `show.py`, shapes chosen by OpenAI also need the `OPENAI_MODEL` environment variable set to a model name. `showai.py` has a default model, so it works without this.

### Animations

| Animation | What it does | How to get it |
| --- | --- | --- |
| Blinking lights | Up to 30 dots that flash between two colors | `blinking lights` in `show.py` |
| Snow | Up to 40 falling flakes | `snow` in `show.py` |
| Bouncing balls | Up to 6 balls that move and bounce off the screen edges | Ask OpenAI for one, as below |

No built-in drawing uses the bouncing balls, so they need an OpenAI key:

```
python tools/showai.py "a red ball bouncing around the screen"
```

OpenAI chooses the drawing commands, so results vary.

## Troubleshooting

- **Board not found:** check the cable, then run `pio device list` to find the port and give it to the script: `python tools/show.py PORT`.
- **Check the connection:** `python tools/showdog.py` lists the ports, draws the dog and prints the board's reply.
- **The board stops answering:** press its reset button, or unplug it and plug it back in.
- **`Could not do that: 'OPENAI_MODEL'`:** set `OPENAI_MODEL`, or use `showai.py`.

## Test without a board

```
python tools/selftest.py
```

This checks the built-in drawings and animations against the firmware's drawing code. It needs a C++ compiler.

## Project layout

| Path | Contents |
| --- | --- |
| `src/main.cpp` | Firmware: receives commands and pictures over USB |
| `src/scene.h` | Firmware: drawing commands and animations |
| `src/drivers/` | Board, screen and font drivers |
| `platformio.ini` | Firmware build settings |
| `tools/show.py` | Main prompt, with the built-in drawings |
| `tools/showai.py` | Drawings made of shapes chosen by OpenAI |
| `tools/showphoto.py` | Full pictures |
| `tools/picture.py` | Converts pictures for the screen and sends them |
| `tools/jingle.py` | Makes the Jingle Bells sound used by `showai.py` on a Mac |
| `tools/showdog.py` | Connection check |
| `tools/selftest.py` | Drawing check without a board |
