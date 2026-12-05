#ifndef FANIZZAE_GUI_H
#define FANIZZAE_GUI_H

#include <stdbool.h>
#include <stdint.h>

enum GuiApp { TerminalGui, FirefoxGui, GuiCount };
enum { GuiWidth = 1024, GuiHeight = 670, GuiTop = 50 };

void gui_open(enum GuiApp app);
void gui_tick(void);
bool gui_draw(enum GuiApp app, uint32_t *pixels);
void gui_key(enum GuiApp app, unsigned int code, int value);
void gui_pointer(enum GuiApp app, int x, int y);
void gui_button(enum GuiApp app, unsigned int button, bool pressed);
void gui_stop(void);

#endif
