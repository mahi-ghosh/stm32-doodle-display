#include <mbed.h>
#include "drivers/LCD_DISCO_F429ZI.h"

LCD_DISCO_F429ZI lcd;
#include "scene.h"

BufferedSerial pc(USBTX, USBRX, 115200);   // the ST-LINK USB cable

// Receives 320 rows of 240 pixels (2 bytes each) and draws them.
// The row arrives in pieces of up to 32 bytes; each piece is answered with "K".
void receive_image() {
    static uint8_t row[480];
    blink_count = snow_count = ball_count = 0;
    pc.write("OK\n", 3);
    for (int y = 0; y < 320; y++) {
        int got = 0;
        auto last = Kernel::Clock::now();
        while (got < 480) {
            int want = 32 - got % 32;
            if (want > 480 - got) want = 480 - got;
            ssize_t k = pc.read(row + got, want);
            if (k > 0) {
                got += k;
                last = Kernel::Clock::now();
                if (got % 32 == 0 && got < 480) pc.write("K", 1);
            } else if (Kernel::Clock::now() - last > 3s) {
                char msg[32];   // give up instead of waiting for ever
                snprintf(msg, sizeof msg, "row %d got %d", y + 1, got);
                lcd.DisplayStringAt(0, 160, (uint8_t *)msg, CENTER_MODE);
                return;
            } else {
                ThisThread::sleep_for(1ms);
            }
        }
        for (int x = 0; x < 240; x++) {
            uint16_t p = row[2 * x] | (row[2 * x + 1] << 8);
            uint32_t r = (p >> 11) * 255 / 31;
            uint32_t g = ((p >> 5) & 63) * 255 / 63;
            uint32_t b = (p & 31) * 255 / 31;
            lcd.DrawPixel(x, y, 0xFF000000 | (r << 16) | (g << 8) | b);
        }
        pc.write("K", 1);   // ready for the next row
    }
}

int main() {
    lcd.Clear(LCD_COLOR_BLACK);
    char line[64];
    int n = 0;
    pc.set_blocking(false);          // keep animating while waiting
    auto next = Kernel::Clock::now();
    // Link test: until a full line arrives, show that the program is alive.
    int rx = 0, ticks_up = 0;
    bool linked = false;
    lcd.SetBackColor(LCD_COLOR_BLACK);
    lcd.SetTextColor(LCD_COLOR_WHITE);
    lcd.DisplayStringAt(0, 100, (uint8_t *)"Ready", CENTER_MODE);
    while (true) {
        if (Kernel::Clock::now() >= next) {
            animate();
            if (!linked) {
                char status[24];
                snprintf(status, sizeof status, "up %d s  rx %d", ++ticks_up / 10, rx);
                lcd.DisplayStringAt(0, 140, (uint8_t *)status, CENTER_MODE);
            }
            next = Kernel::Clock::now() + 100ms;
        }
        char c;
        if (pc.read(&c, 1) != 1) continue;
        rx++;
        if (c != '\n') {
            if (n < 63) line[n++] = c;
            continue;
        }
        line[n] = '\0';
        n = 0;
        linked = true;
        if (strcmp(line, "IMAGE") == 0) {
            receive_image();
            continue;
        }
        const char *reply = draw_command(line) ? "OK\n" : "NO\n";
        pc.write(reply, 3);
    }
}
