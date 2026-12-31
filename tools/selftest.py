"""Checks the drawings against the real firmware rules, without a board.

Compiles src/scene.h with a pretend screen and feeds it every built-in drawing.
Needs a C++ compiler (on a Mac: xcode-select --install).
Run:  python tools/selftest.py
"""
import ast
import os
import shutil
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.join(TOOLS, "..", "src", "scene.h")

FAKE_SCREEN = r'''
#include <cstdint>
#include <cstdio>
#include <cstring>
#define CENTER_MODE 1
enum { LCD_COLOR_BLACK = 1, LCD_COLOR_WHITE, LCD_COLOR_RED, LCD_COLOR_GREEN, LCD_COLOR_BLUE,
       LCD_COLOR_YELLOW, LCD_COLOR_ORANGE, LCD_COLOR_DARKGREEN, LCD_COLOR_DARKRED, LCD_COLOR_BROWN };
static int outside = 0;
struct Screen {
    uint32_t p[320][240];
    void DrawPixel(int x, int y, uint32_t c) { if (x < 0 || x >= 240 || y < 0 || y >= 320) outside++; else p[y][x] = c; }
    uint32_t ReadPixel(int x, int y) { if (x < 0 || x >= 240 || y < 0 || y >= 320) { outside++; return 0; } return p[y][x]; }
    void Clear(uint32_t c) { for (int y = 0; y < 320; y++) for (int x = 0; x < 240; x++) p[y][x] = c; }
    void SetTextColor(uint32_t) {}
    void SetBackColor(uint32_t) {}
    void FillRect(int, int, int, int) {}
    void FillCircle(int, int, int) {}
    void FillTriangle(int, int, int, int, int, int) {}
    void DisplayStringAt(int, int, uint8_t *, int) {}
} lcd;
#include "scene.h"
int main() {
    char line[128];
    int bad = 0;
    while (fgets(line, sizeof line, stdin)) {
        line[strcspn(line, "\n")] = 0;
        if (!draw_command(line)) { printf("rejected: %s\n", line); bad++; }
        for (int i = 0; i < 200; i++) animate();
    }
    printf("rejected %d, pixels outside screen %d\n", bad, outside);
    return bad || outside;
}
'''


def drawings():
    """Reads the command lists from show.py without needing pyserial."""
    with open(os.path.join(TOOLS, "show.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("LIGHTS", "TREE", "SNOWMAN", "DOG"):
            # a plain list expression from our own show.py
            found[node.targets[0].id] = eval(compile(ast.Expression(node.value), "show.py", "eval"), dict(found))
    del found["LIGHTS"]
    found["MOTION"] = ["CLEAR 4", "BLINK 30 60 4 2 1", "SNOW 40", "MOVE 60 80 20 2 15 15",
                       "MOVE 200 280 12 5 -15 -11"]
    return found


def main():
    compiler = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        sys.exit("No C++ compiler found. On a Mac run: xcode-select --install")
    failed = 0
    with tempfile.TemporaryDirectory() as work:
        source, program = os.path.join(work, "t.cpp"), os.path.join(work, "t")
        shutil.copy(SCENE, work)
        with open(source, "w") as f:
            f.write(FAKE_SCREEN)
        subprocess.run([compiler, "-std=c++14", source, "-o", program], check=True)
        for name, lines in drawings().items():
            run = subprocess.run([program], input="\n".join(lines) + "\n",
                                 capture_output=True, text=True)
            print(name, "PASS" if run.returncode == 0 else "FAIL", "-", run.stdout.strip())
            failed += run.returncode != 0
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
