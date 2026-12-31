// Drawing commands plus animations: blinking dots, bouncing balls and falling snow.
struct Blink { int x, y, r, c1, c2; };
static Blink blinks[30];
static int blink_count = 0, snow_count = 0, ticks = 0, pen = 1;
struct Flake { int x, y; uint32_t under[4]; bool shown; };
static Flake flakes[40];
// A ball remembers what is underneath it, so it can move without leaving a trail.
struct Ball { int x, y, r, c, dx, dy; bool shown; uint32_t under[41 * 41]; };
static Ball balls[6];
static int ball_count = 0;

static const uint32_t colors[] = {
    LCD_COLOR_BLACK, LCD_COLOR_WHITE, LCD_COLOR_RED, LCD_COLOR_GREEN,
    LCD_COLOR_BLUE, LCD_COLOR_YELLOW, LCD_COLOR_ORANGE,
    LCD_COLOR_DARKGREEN, LCD_COLOR_DARKRED, LCD_COLOR_BROWN};

void hide_snow() {
    for (int i = snow_count - 1; i >= 0; i--) {
        Flake &f = flakes[i];
        if (!f.shown) continue;
        for (int k = 0; k < 4; k++) lcd.DrawPixel(f.x + k % 2, f.y + k / 2, f.under[k]);
        f.shown = false;
    }
}

void hide_balls() {
    for (int i = ball_count - 1; i >= 0; i--) {   // newest first
        Ball &b = balls[i];
        if (!b.shown) continue;
        int w = 2 * b.r + 1;
        for (int k = 0; k < w * w; k++)
            lcd.DrawPixel(b.x - b.r + k % w, b.y - b.r + k / w, b.under[k]);
        b.shown = false;
    }
}

void move_balls() {
    for (int i = 0; i < ball_count; i++) {
        Ball &b = balls[i];
        if (b.x + b.dx < b.r || b.x + b.dx >= 240 - b.r) b.dx = -b.dx;   // bounce
        if (b.y + b.dy < b.r || b.y + b.dy >= 320 - b.r) b.dy = -b.dy;
        if (b.x + b.dx >= b.r && b.x + b.dx < 240 - b.r) b.x += b.dx;
        if (b.y + b.dy >= b.r && b.y + b.dy < 320 - b.r) b.y += b.dy;
        int w = 2 * b.r + 1;
        for (int k = 0; k < w * w; k++)
            b.under[k] = lcd.ReadPixel(b.x - b.r + k % w, b.y - b.r + k / w);
        lcd.SetTextColor(colors[b.c]);
        lcd.FillCircle(b.x, b.y, b.r);
        b.shown = true;
    }
    lcd.SetTextColor(colors[pen]);
}

// Call about ten times a second.
void animate() {
    ticks++;
    hide_snow();
    hide_balls();
    if (ticks % 5 == 0) {
        for (int i = 0; i < blink_count; i++) {
            Blink &b = blinks[i];
            lcd.SetTextColor(colors[(ticks / 5 + i) % 2 ? b.c1 : b.c2]);
            lcd.FillCircle(b.x, b.y, b.r);
        }
        lcd.SetTextColor(colors[pen]);
    }
    move_balls();
    for (int i = 0; i < snow_count; i++) {
        Flake &f = flakes[i];
        f.y += 2 + i % 3;
        if (f.y > 318) f.y = 0;
        for (int k = 0; k < 4; k++) {
            f.under[k] = lcd.ReadPixel(f.x + k % 2, f.y + k / 2);
            lcd.DrawPixel(f.x + k % 2, f.y + k / 2, LCD_COLOR_WHITE);
        }
        f.shown = true;
    }
}

// Draws one text command. Returns false if it is unknown or off the screen.
bool draw_command(const char *s) {
    int a, b, c, d, e, f;
    char text[21];
    hide_snow();   // so new shapes are not drawn over flakes
    hide_balls();

    if (sscanf(s, "COLOR %d", &a) == 1 && a >= 0 && a < 10) {
        pen = a;
        lcd.SetTextColor(colors[a]);
    } else if (sscanf(s, "CLEAR %d", &a) == 1 && a >= 0 && a < 10) {
        lcd.Clear(colors[a]);
        lcd.SetBackColor(colors[a]);
        blink_count = snow_count = ball_count = 0;
    } else if (sscanf(s, "RECT %d %d %d %d", &a, &b, &c, &d) == 4 &&
               a >= 0 && b >= 0 && c > 0 && d > 0 && c <= 240 - a && d <= 320 - b) {
        lcd.FillRect(a, b, c, d);
    } else if (sscanf(s, "CIRCLE %d %d %d", &a, &b, &c) == 3 &&
               c > 0 && c < 120 && a >= c && a < 240 - c && b >= c && b < 320 - c) {
        lcd.FillCircle(a, b, c);
    } else if (sscanf(s, "TRI %d %d %d %d %d %d", &a, &b, &c, &d, &e, &f) == 6 &&
               a >= 0 && a < 240 && b >= 0 && b < 240 && c >= 0 && c < 240 &&
               d >= 0 && d < 320 && e >= 0 && e < 320 && f >= 0 && f < 320) {
        lcd.FillTriangle(a, b, c, d, e, f);
    } else if (sscanf(s, "TEXT %d %20[^\n]", &a, text) == 2 && a >= 0 && a <= 304) {
        lcd.DisplayStringAt(0, a, (uint8_t *)text, CENTER_MODE);
    } else if (sscanf(s, "BLINK %d %d %d %d %d", &a, &b, &c, &d, &e) == 5 &&
               blink_count < 30 && c > 0 && c < 120 && a >= c && a < 240 - c &&
               b >= c && b < 320 - c && d >= 0 && d < 10 && e >= 0 && e < 10) {
        blinks[blink_count++] = {a, b, c, d, e};
    } else if (sscanf(s, "SNOW %d", &a) == 1 && a >= 0 && a <= 40) {
        snow_count = a;
        for (int i = 0; i < a; i++) flakes[i] = {(i * 97) % 238, (i * 53) % 318, {}, false};
    } else if (sscanf(s, "MOVE %d %d %d %d %d %d", &a, &b, &c, &d, &e, &f) == 6 &&
               ball_count < 6 && c > 0 && c <= 20 && a >= c && a < 240 - c &&
               b >= c && b < 320 - c && d >= 0 && d < 10 &&
               e >= -15 && e <= 15 && f >= -15 && f <= 15) {
        Ball &m = balls[ball_count++];
        m.x = a; m.y = b; m.r = c; m.c = d; m.dx = e; m.dy = f; m.shown = false;
    } else {
        return false;
    }
    return true;
}
