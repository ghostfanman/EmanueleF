#define _POSIX_C_SOURCE 200809L
#include <dirent.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <linux/input.h>
#include <linux/kd.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/utsname.h>
#include <time.h>
#include <unistd.h>

#include "font.h"
#include "gui.h"

enum { Width = 1024, Height = 768, NoteCapacity = 1536 };
enum App { Overview, Files, Notes, System, Terminal, Firefox, AppCount };

static const uint32_t ink = 0xecf4ef, mint = 0xa9f2d7, muted = 0xb5c5c0;
static const uint32_t chrome = 0x182021, paper = 0x20282a, card = 0x2a3435;
static const uint32_t border = 0x425250, dark = 0x13251e;
static uint32_t backdrop[Width * Height];
static const char *titles[] = {"Arbeitsplatz", "Dateien", "Notizen", "System",
                               "Terminal", "Firefox"};
static const char home_path[] = "/home/fanizzae";
static const char note_path[] = "/home/fanizzae/Notiz.txt";
static bool persistent_storage;
static uint32_t pixels[Width * Height];
static enum App app = Overview;
static bool window_open = true, dragging, shift_left, shift_right, shutdown_requested;
static int wx = 264, wy = 151, mx = 230, my = 603, offset_x, offset_y;
static char note[NoteCapacity] = "Willkommen bei FanizzaE.";
static size_t note_length;
static const char *status = "Bereit";
static char clock_text[16];
static unsigned int held_buttons;

static bool external_app(void)
{
    return window_open && (app == Terminal || app == Firefox);
}

static enum GuiApp gui_app(void)
{
    return app == Terminal ? TerminalGui : FirefoxGui;
}

static bool contains(int px, int py, int x, int y, int width, int height)
{
    return px >= x && px < x + width && py >= y && py < y + height;
}

static void rect(int x, int y, int width, int height, uint32_t color)
{
    int right = x + width < Width ? x + width : Width;
    int bottom = y + height < Height ? y + height : Height;

    for (int row = y < 0 ? 0 : y; row < bottom; row++)
        for (int col = x < 0 ? 0 : x; col < right; col++)
            pixels[row * Width + col] = color;
}

static void text(int x, int y, const char *value, uint32_t color, int scale, bool heavy)
{
    const unsigned short (*font)[16] = heavy ? bold : regular;

    static const char extra[] = "ÄÖÜäöüß";

    for (; *value; value++, x += 9 * scale) {
        unsigned int ch = (unsigned char)*value, glyph = '?' - 32;
        if (ch >= 32 && ch <= 126) {
            glyph = ch - 32;
        } else if (ch == 0xc3 && value[1]) {
            /* Two-byte UTF-8 sequence for the German letters in font.py. */
            for (unsigned int i = 0; i + 1 < sizeof extra; i += 2)
                if ((unsigned char)extra[i + 1] == (unsigned char)value[1])
                    glyph = 95 + i / 2;
            value++;
        }
        for (int row = 0; row < 16; row++)
            for (int col = 0; col < 9; col++)
                if (font[glyph][row] & (1u << col))
                    rect(x + col * scale, y + row * scale, scale, scale, color);
    }
}

static void label(int x, int y, const char *value)
{
    text(x, y, value, muted, 1, true);
}

static void rounded(int x, int y, int width, int height, uint32_t color)
{
    static const int inset[] = {5, 3, 2, 1, 1};
    for (int i = 0; i < 5; i++) {
        rect(x + inset[i], y + i, width - 2 * inset[i], 1, color);
        rect(x + inset[i], y + height - 1 - i, width - 2 * inset[i], 1, color);
    }
    rect(x, y + 5, width, height - 10, color);
}

static void panel(int x, int y, int width, int height, uint32_t fill)
{
    rounded(x, y, width, height, border);
    rounded(x + 1, y + 1, width - 2, height - 2, fill);
}

static void button(int x, int y, int width, const char *value, bool selected)
{
    bool hover = contains(mx, my, x, y, width, 34);
    rounded(x, y, width, 34, selected ? mint : (hover ? border : card));
    text(x + 12, y + 8, value, selected ? dark : ink, 1, true);
}

static void icon(enum App item, int x, int y)
{
    static const uint32_t accents[] = {0, 0xf0cd91, 0xb4ccd9, 0xb9d6c1,
                                       0xa9f2d7, 0xcbbded};
    uint32_t color = accents[item];
    switch (item) {
    case Files:
        rect(x + 2, y + 9, 12, 6, color);
        rounded(x + 2, y + 13, 30, 18, color);
        break;
    case Notes:
        rounded(x + 6, y + 4, 23, 29, color);
        rect(x + 11, y + 12, 13, 2, dark);
        rect(x + 11, y + 18, 10, 2, dark);
        break;
    case System:
        rounded(x + 1, y + 6, 32, 23, color);
        rect(x + 5, y + 10, 24, 14, dark);
        rect(x + 15, y + 28, 4, 3, color);
        rect(x + 9, y + 31, 16, 2, color);
        break;
    case Terminal:
        rounded(x + 1, y + 6, 32, 24, color);
        text(x + 7, y + 9, ">_", dark, 1, true);
        break;
    case Firefox:
        rounded(x + 2, y + 5, 31, 26, color);
        rect(x + 6, y + 13, 23, 13, dark);
        rect(x + 7, y + 9, 4, 2, dark);
        break;
    case Overview:
    case AppCount:
        break;
    }
}

static int tile_x(enum App item)
{
    return wx + 36 + (item - Files) % 3 * 157;
}

static int tile_y(enum App item)
{
    return wy + 153 + (item - Files) / 3 * 98;
}

static void draw_overview(void)
{
    static const char *keys[] = {"", "F3", "F4", "F5", "F7", "F8"};
    for (int row = 0; row < 50; row++)
        memcpy(pixels + (wy + 63 + row) * Width + wx + 36,
               wordmark[row], sizeof(wordmark[row]));
    rect(wx + 36, wy + 125, 470, 1, border);
    for (enum App item = Files; item < AppCount; item++) {
        int x = tile_x(item), y = tile_y(item);
        bool hover = contains(mx, my, x, y, 143, 89);
        panel(x, y, 143, 89, hover ? border : card);
        icon(item, x + 12, y + 9);
        text(x + 110, y + 13, keys[item], muted, 1, false);
        text(x + 12, y + 56, titles[item], ink, 1, true);
    }
}

static void draw_notes(void)
{
    int row = 0, col = 0;
    label(wx + 25, wy + 60, "NOTIZ.TXT");
    panel(wx + 24, wy + 85, 496, 238, chrome);
    for (size_t i = 0; i < note_length && row < 12; i++) {
        if (note[i] == '\n') {
            row++;
            col = 0;
            continue;
        }
        char letter[] = {note[i], 0};
        text(wx + 35 + col * 9, wy + 96 + row * 18, letter, ink, 1, false);
        if (++col == 52) {
            row++;
            col = 0;
        }
    }
    if (row < 12)
        rect(wx + 34 + col * 9, wy + 98 + row * 18, 2, 14, mint);
    button(wx + 24, wy + 339, 133, "Speichern", true);
    label(wx + 175, wy + 348, persistent_storage ?
          "Speichert auf der Festplatte." : "Datei bleibt bis zum Neustart im RAM.");
}

static void draw_files(void)
{
    DIR *dir = opendir(home_path);
    struct dirent *entry;
    int count = 0;
    label(wx + 25, wy + 61, home_path);
    panel(wx + 24, wy + 88, 496, 235, chrome);
    if (dir) {
        while ((entry = readdir(dir)) != NULL && count < 7) {
            if (entry->d_name[0] == '.')
                continue;
            char name[49];
            snprintf(name, sizeof(name), "%.48s", entry->d_name);
            button(wx + 35, wy + 99 + count * 31, 466, name, false);
            count++;
        }
        closedir(dir);
    }
    if (!count)
        text(wx + 37, wy + 106, "Hier erscheinen deine gespeicherten Notizen.", muted, 1, false);
}

static void draw_system(void)
{
    struct utsname system;
    label(wx + 25, wy + 61, "SYSTEMINFORMATIONEN");
    text(wx + 25, wy + 105, "FanizzaE 0.4", ink, 2, true);
    if (uname(&system) == 0) {
        text(wx + 26, wy + 177, "Kernel", muted, 1, true);
        text(wx + 152, wy + 177, system.release, ink, 1, false);
        text(wx + 26, wy + 213, "Architektur", muted, 1, true);
        text(wx + 152, wy + 213, system.machine, ink, 1, false);
    }
    text(wx + 26, wy + 249, "Dateisystem", muted, 1, true);
    text(wx + 152, wy + 249, access("/etc/fanizzae-installed", F_OK) == 0 ? "Ext4" : "Initramfs", ink, 1, false);
    text(wx + 26, wy + 285, "Nutzerdaten", muted, 1, true);
    text(wx + 152, wy + 285, persistent_storage ?
         "Ext4 auf der Festplatte" : "Im RAM", ink, 1, false);
}

static void draw(void)
{
    memcpy(pixels, backdrop, sizeof(pixels));
    rect(0, 0, Width, 50, chrome);
    rect(0, 49, Width, 1, border);
    for (int row = 0; row < 22; row++) {
        int x = 25 - row / 4;
        rect(x, 14 + row, row < 4 ? 21 : (row >= 9 && row < 13 ? 16 : 5), 1, mint);
    }
    text(55, 15, "FanizzaE", ink, 1, true);
    text(Width - 80, 15, clock_text, ink, 1, true);
    panel(8, 63, 182, 347, chrome);
    label(30, 79, "Programme");
    for (enum App item = Overview; item < AppCount; item++)
        button(18, 112 + item * 48, 161, titles[item], window_open && app == item);

    if (external_app()) {
        button(241, 8, 157, "Desktop (F9)", false);
        text(421, 15, titles[app], ink, 1, true);
        rect(0, GuiTop, Width, GuiHeight, chrome);
        if (!gui_draw(gui_app(), pixels + GuiTop * Width))
            text(32, 78, "Anwendung startet oder wurde beendet.", ink, 1, false);
    } else if (window_open) {
        rounded(wx + 4, wy + 6, 544, 395, 0x111718);
        panel(wx, wy, 544, 395, paper);
        rect(wx + 1, wy + 39, 542, 1, border);
        text(wx + 20, wy + 12, titles[app], ink, 1, true);
        button(wx + 499, wy + 4, 34, "x", false);
        switch (app) {
        case Overview: draw_overview(); break;
        case Notes: draw_notes(); break;
        case Files: draw_files(); break;
        case System: draw_system(); break;
        case Terminal:
        case Firefox:
        case AppCount:
            break;
        }
    }

    rect(0, 720, Width, 48, chrome);
    rect(0, 720, Width, 1, border);
    text(21, 735, status, ink, 1, false);
    text(781, 735, external_app() ? "F9 Desktop | F12 Aus" :
         "F1 Hilfe | Esc Schließen", ink, 1, false);
    for (int row = 0; row < 16; row++) {
        int width = row < 12 ? row / 2 + 2 : 3;
        rect(mx, my + row, width, 1, dark);
        if (row > 0 && row < 11)
            rect(mx + 1, my + row, width - 2, 1, ink);
    }
}

static int bound(int value, int lower, int upper)
{
    if (value < lower)
        return lower;
    if (value > upper)
        return upper;
    return value;
}

static unsigned long channel(unsigned int value, struct fb_bitfield field)
{
    if (!field.length || field.length > 16)
        return 0;
    return ((value * ((1u << field.length) - 1) + 127) / 255) << field.offset;
}

static void present(uint8_t *buffer, const struct fb_var_screeninfo *var,
                    const struct fb_fix_screeninfo *fix)
{
    unsigned int bytes = var->bits_per_pixel / 8;
    bool matching = var->xres == Width && var->yres == Height;
    for (unsigned int y = 0; y < var->yres; y++) {
        unsigned int src_y = matching ? y : y * Height / var->yres;
        uint8_t *dst = buffer + (y + var->yoffset) * fix->line_length + var->xoffset * bytes;
        if (matching && bytes == 4 && var->red.offset == 16 && var->green.offset == 8 &&
            var->blue.offset == 0 && var->red.length == 8 && var->green.length == 8 &&
            var->blue.length == 8) {
            memcpy(dst, pixels + src_y * Width, Width * sizeof(*pixels));
            continue;
        }
        for (unsigned int x = 0; x < var->xres; x++, dst += bytes) {
            uint32_t color = pixels[src_y * Width + x * Width / var->xres];
            uint32_t packed = channel(color >> 16, var->red) |
                              channel((color >> 8) & 255, var->green) |
                              channel(color & 255, var->blue);
            memcpy(dst, &packed, bytes);
        }
    }
}

static void launch(enum App chosen)
{
    if (external_app()) {
        for (unsigned int button = 1; button <= 3; button++)
            if (held_buttons & (1u << button))
                gui_button(gui_app(), button, false);
        held_buttons = 0;
    }
    app = chosen;
    window_open = true;
    status = titles[chosen];
    if (external_app())
        gui_open(gui_app());
}

static bool load_note(void)
{
    FILE *file = fopen(note_path, "r");
    if (!file)
        return false;
    char data[NoteCapacity];
    size_t length = fread(data, 1, sizeof(data), file);
    bool valid = !ferror(file) && length < sizeof(data);
    fclose(file);
    if (!valid)
        return false;
    memcpy(note, data, length);
    note[length] = '\0';
    note_length = length;
    return true;
}

static void save_note(void)
{
    char temporary[] = "/home/fanizzae/.note.XXXXXX";
    int fd = mkstemp(temporary);
    bool saved = false;
    if (fd >= 0) {
        ssize_t written = write(fd, note, note_length);
        bool flushed = written == (ssize_t)note_length && fsync(fd) == 0;
        if (close(fd) == 0 && flushed && rename(temporary, note_path) == 0) {
            int directory = open(home_path, O_RDONLY | O_DIRECTORY);
            if (directory >= 0) {
                saved = fsync(directory) == 0;
                close(directory);
            }
        }
        unlink(temporary);
    }
    status = saved ? "Notiz gespeichert" : "Speichern fehlgeschlagen";
}

static void click(bool pressed)
{
    if (!pressed) {
        dragging = false;
        return;
    }
    for (enum App item = Overview; item < AppCount; item++) {
        if (contains(mx, my, 18, 112 + item * 48, 161, 34)) {
            launch(item);
            return;
        }
    }
    if (!window_open)
        return;
    if (contains(mx, my, wx + 499, wy + 3, 34, 34)) {
        window_open = false;
        status = "Bereit";
        return;
    }
    if (contains(mx, my, wx, wy, 544, 38)) {
        dragging = true;
        offset_x = mx - wx;
        offset_y = my - wy;
        return;
    }
    if (app == Overview)
        for (enum App item = Files; item < AppCount; item++)
            if (contains(mx, my, tile_x(item), tile_y(item), 143, 89))
                launch(item);
    if (app == Notes && contains(mx, my, wx + 24, wy + 339, 133, 34))
        save_note();
    if (app == Files && contains(mx, my, wx + 35, wy + 99, 466, 34) &&
        load_note())
        launch(Notes);
}

static void key(unsigned int code, int value)
{
    static const char keys[KEY_SPACE + 1] = {
        [KEY_Q]='q', [KEY_W]='w', [KEY_E]='e', [KEY_R]='r', [KEY_T]='t',
        [KEY_Y]='z', [KEY_U]='u', [KEY_I]='i', [KEY_O]='o', [KEY_P]='p',
        [KEY_A]='a', [KEY_S]='s', [KEY_D]='d', [KEY_F]='f', [KEY_G]='g',
        [KEY_H]='h', [KEY_J]='j', [KEY_K]='k', [KEY_L]='l', [KEY_Z]='y',
        [KEY_X]='x', [KEY_C]='c', [KEY_V]='v', [KEY_B]='b', [KEY_N]='n',
        [KEY_M]='m', [KEY_SPACE]=' ', [KEY_ENTER]='\n', [KEY_DOT]='.',
        [KEY_COMMA]=',', [KEY_MINUS]='-', [KEY_SLASH]='-', [KEY_0]='0',
        [KEY_1]='1', [KEY_2]='2', [KEY_3]='3', [KEY_4]='4', [KEY_5]='5',
        [KEY_6]='6', [KEY_7]='7', [KEY_8]='8', [KEY_9]='9',
    };

    if (code == KEY_LEFTSHIFT)
        shift_left = value != 0;
    if (code == KEY_RIGHTSHIFT)
        shift_right = value != 0;
    if (!value)
        return;
    if (code == KEY_ESC) {
        window_open = false;
        status = "Bereit";
    }
    if (code == KEY_F1)
        status = "F2 Arbeitsplatz | F3 Dateien | F4 Notizen | F7 Terminal | F8 Firefox | F12 Aus";
    if (code == KEY_F12)
        shutdown_requested = true;
    if (code == KEY_F7)
        launch(Terminal);
    if (code == KEY_F8)
        launch(Firefox);
    if (code >= KEY_F2 && code <= KEY_F5)
        launch((enum App)(code - KEY_F2));
    if (code == KEY_F6 && window_open && app == Notes)
        save_note();
    if (!window_open || app != Notes)
        return;
    if (code == KEY_BACKSPACE && note_length > 0) {
        note[--note_length] = '\0';
        return;
    }
    if (code > KEY_SPACE || !keys[code] || note_length >= sizeof(note) - 1)
        return;
    char ch = keys[code];
    if ((shift_left || shift_right) && ch >= 'a' && ch <= 'z')
        ch = (char)(ch - 'a' + 'A');
    int row = 0, col = 0;
    for (size_t i = 0; i < note_length; i++) {
        if (note[i] == '\n' || ++col == 52) {
            row++;
            col = 0;
        }
    }
    if (row >= 11 && (ch == '\n' || col >= 51)) {
        status = "Notiz ist voll";
        return;
    }
    note[note_length++] = ch;
    note[note_length] = '\0';
}

static int absolute_position(int value, const struct input_absinfo *axis, int size)
{
    if (axis->maximum <= axis->minimum)
        return 0;
    int64_t offset = (int64_t)value - axis->minimum;
    int64_t range = (int64_t)axis->maximum - axis->minimum;
    return bound((int)(offset * (size - 1) / range), 0, size - 1);
}

static void input(const struct input_event *event, const struct input_absinfo axes[2])
{
    if (event->type == EV_KEY) {
        bool pressed = event->value != 0;
        if (external_app()) {
            switch (event->code) {
            case KEY_F9:
                if (pressed)
                    launch(Overview);
                return;
            case KEY_F12:
                if (pressed)
                    shutdown_requested = true;
                return;
            case BTN_LEFT:
            case BTN_MIDDLE:
            case BTN_RIGHT: {
                unsigned int button = event->code == BTN_LEFT ? 1 :
                                      event->code == BTN_MIDDLE ? 2 : 3;
                unsigned int mask = 1u << button;
                if (my < GuiTop && button == 1 && pressed &&
                    contains(mx, my, 241, 8, 157, 34)) {
                    launch(Overview);
                    return;
                }
                if ((my >= GuiTop && my < GuiTop + GuiHeight && pressed) ||
                    (!pressed && (held_buttons & mask))) {
                    gui_button(gui_app(), button, pressed);
                    if (pressed)
                        held_buttons |= mask;
                    else
                        held_buttons &= ~mask;
                }
                return;
            }
            default:
                gui_key(gui_app(), event->code, event->value);
                return;
            }
        }
        if (event->code == BTN_LEFT)
            click(pressed);
        else
            key(event->code, event->value);
    }
    if (event->type == EV_REL) {
        if (event->code == REL_X)
            mx = bound(mx + event->value, 0, Width - 1);
        if (event->code == REL_Y)
            my = bound(my + event->value, 0, Height - 1);
        if (external_app() && (event->code == REL_WHEEL || event->code == REL_HWHEEL)) {
            unsigned int button = event->code == REL_WHEEL ?
                (event->value > 0 ? 4 : 5) : (event->value > 0 ? 7 : 6);
            int steps = bound(abs(event->value), 0, 10);
            for (int step = 0; step < steps; step++) {
                gui_button(gui_app(), button, true);
                gui_button(gui_app(), button, false);
            }
        }
    }
    if (event->type == EV_ABS) {
        if (event->code == ABS_X)
            mx = absolute_position(event->value, &axes[0], Width);
        if (event->code == ABS_Y)
            my = absolute_position(event->value, &axes[1], Height);
    }
    if (external_app() && (event->type == EV_REL || event->type == EV_ABS))
        gui_pointer(gui_app(), mx, my - GuiTop);
    if (dragging && (event->type == EV_REL || event->type == EV_ABS)) {
        wx = bound(mx - offset_x, 200, Width - 552);
        wy = bound(my - offset_y, 51, 315);
    }
}

int main(void)
{
    struct fb_var_screeninfo var;
    struct fb_fix_screeninfo fix;
    int fb = open("/dev/fb0", O_RDWR);
    if (fb < 0 || ioctl(fb, FBIOGET_VSCREENINFO, &var) < 0 ||
        ioctl(fb, FBIOGET_FSCREENINFO, &fix) < 0) {
        perror("Framebuffer");
        return 1;
    }
    unsigned int bytes = var.bits_per_pixel / 8;
    if (bytes < 2 || bytes > 4 || !var.xres || !var.yres ||
        ((uint64_t)var.xoffset + var.xres) * bytes > fix.line_length ||
        ((uint64_t)var.yoffset + var.yres) * fix.line_length > fix.smem_len) {
        fputs("Framebufferformat nicht unterstützt\n", stderr);
        return 1;
    }
    uint8_t *buffer = calloc(1, fix.smem_len);
    if (!buffer) {
        perror("Framebuffer-Speicher");
        return 1;
    }
    FILE *wallpaper = fopen("/usr/share/backgrounds/fanizzae/klassik.bgrx", "rb");
    if (!wallpaper || fread(backdrop, sizeof(backdrop), 1, wallpaper) != 1)
        for (size_t i = 0; i < Width * Height; i++)
            backdrop[i] = chrome;
    if (wallpaper)
        fclose(wallpaper);
    int tty = open("/dev/tty0", O_RDWR);
    if (tty >= 0)
        ioctl(tty, KDSETMODE, KD_GRAPHICS);
    struct pollfd devices[32];
    struct input_absinfo axes[32][2] = {0};
    nfds_t count = 0;
    for (int i = 0; i < 32; i++) {
        char path[40];
        snprintf(path, sizeof(path), "/dev/input/event%d", i);
        int fd = open(path, O_RDONLY | O_NONBLOCK);
        if (fd >= 0) {
            ioctl(fd, EVIOCGABS(ABS_X), &axes[count][0]);
            ioctl(fd, EVIOCGABS(ABS_Y), &axes[count][1]);
            devices[count++] = (struct pollfd){.fd = fd, .events = POLLIN};
        }
    }
    const char *storage = getenv("FANIZZAE_STORAGE");
    persistent_storage = storage && (strcmp(storage, "disk") == 0 || strcmp(storage, "installed") == 0);
    if (storage && strcmp(storage, "error") == 0)
        status = "Datendisk konnte nicht geladen werden. Nur RAM aktiv.";
    note_length = strlen(note);
    load_note();
    printf("FanizzaE Desktop: %ux%u, %lu Eingabegeräte\n",
           var.xres, var.yres, (unsigned long)count);
    fflush(stdout);
    bool dirty = true;
    time_t shown_minute = -1;
    while (!shutdown_requested) {
        gui_tick();
        time_t now = time(NULL);
        if (dirty || external_app() || now / 60 != shown_minute) {
            struct tm *tm = localtime(&now);
            if (tm)
                strftime(clock_text, sizeof(clock_text), "%H:%M", tm);
            draw();
            present(buffer, &var, &fix);
            size_t length = ((size_t)var.yoffset + var.yres) * fix.line_length;
            if (lseek(fb, 0, SEEK_SET) < 0 || write(fb, buffer, length) != (ssize_t)length) {
                perror("Framebuffer-Ausgabe");
                if (tty >= 0)
                    ioctl(tty, KDSETMODE, KD_TEXT);
                return 1;
            }
            shown_minute = now / 60;
            dirty = false;
        }
        int ready = poll(devices, count, external_app() ? 35 : 200);
        if (ready <= 0)
            continue;
        for (nfds_t i = 0; i < count; i++) {
            if (devices[i].revents & (POLLERR | POLLHUP | POLLNVAL)) {
                close(devices[i].fd);
                devices[i].fd = -1;
            }
            if (!(devices[i].revents & POLLIN))
                continue;
            struct input_event event;
            while (read(devices[i].fd, &event, sizeof(event)) == sizeof(event)) {
                if (event.type == EV_KEY || event.type == EV_REL || event.type == EV_ABS) {
                    input(&event, axes[i]);
                    dirty = true;
                }
            }
        }
    }
    gui_stop();
    return 12;
}
