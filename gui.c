#define _DEFAULT_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <grp.h>
#include <signal.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#include "gui.h"

extern int XTestFakeKeyEvent(Display *, unsigned int, Bool, unsigned long);
extern int XTestFakeButtonEvent(Display *, unsigned int, Bool, unsigned long);
extern int XTestFakeMotionEvent(Display *, int, int, int, unsigned long);

struct Session {
    const char *address;
    const char *app;
    Display *display;
    pid_t server;
    pid_t child;
    bool pending;
};

static struct Session sessions[GuiCount] = {
    [TerminalGui] = {.address = ":1", .app = "terminal"},
    [FirefoxGui] = {.address = ":2", .app = "firefox"},
};

static int window_error(Display *display, XErrorEvent *event)
{
    (void)display;
    (void)event;
    return 0;
}

static pid_t start(const char *action, const struct Session *session)
{
    pid_t pid = fork();
    if (pid != 0)
        return pid > 0 ? pid : 0;
    setpgid(0, 0);
    if (initgroups("fanizzae", 1000) != 0 || setgid(1000) != 0 || setuid(1000) != 0)
        _exit(126);
    execl("/bin/app-session", "app-session", action, session->address, session->app,
          (char *)NULL);
    _exit(127);
}

void gui_open(enum GuiApp app)
{
    struct Session *session = &sessions[app];
    if (!session->server)
        session->server = start("server", session);
    if (!session->child)
        session->pending = true;
}

static void manage(Display *display)
{
    while (XPending(display)) {
        XEvent event;
        XNextEvent(display, &event);
        if (event.type == MapRequest) {
            Window window = event.xmaprequest.window;
            Window parent;
            if (!XGetTransientForHint(display, window, &parent)) {
                XSetWindowBorderWidth(display, window, 0);
                XMoveResizeWindow(display, window, 0, 0, GuiWidth, GuiHeight);
            }
            XMapRaised(display, window);
            XSetInputFocus(display, window, RevertToPointerRoot, CurrentTime);
        }
        if (event.type == ConfigureRequest) {
            XConfigureRequestEvent *request = &event.xconfigurerequest;
            XWindowChanges changes = {.x = request->x, .y = request->y,
                .width = request->width, .height = request->height,
                .border_width = request->border_width, .sibling = request->above,
                .stack_mode = request->detail};
            Window parent;
            unsigned int mask = request->value_mask;
            if (!XGetTransientForHint(display, request->window, &parent))
                mask &= ~(CWX | CWY | CWWidth | CWHeight | CWBorderWidth);
            if (mask)
                XConfigureWindow(display, request->window, mask, &changes);
        }
    }
}

void gui_tick(void)
{
    for (size_t i = 0; i < GuiCount; i++) {
        struct Session *session = &sessions[i];
        if (session->child && waitpid(session->child, NULL, WNOHANG) == session->child)
            session->child = 0;
        if (!session->server)
            continue;
        if (!session->display) {
            if (waitpid(session->server, NULL, WNOHANG) == session->server) {
                session->server = 0;
                continue;
            }
            session->display = XOpenDisplay(session->address);
            if (!session->display)
                continue;
            XSetErrorHandler(window_error);
            XSelectInput(session->display, DefaultRootWindow(session->display),
                         SubstructureRedirectMask | SubstructureNotifyMask);
            XSetWindowBackground(session->display, DefaultRootWindow(session->display), 0x20243d);
            XClearWindow(session->display, DefaultRootWindow(session->display));
            XSync(session->display, False);
        }
        if (session->pending && !session->child) {
            session->child = start("client", session);
            session->pending = false;
        }
        manage(session->display);
    }
}

bool gui_draw(enum GuiApp app, uint32_t *pixels)
{
    struct Session *session = &sessions[app];
    if (!session->display || !session->child)
        return false;
    XImage *image = XGetImage(session->display, DefaultRootWindow(session->display),
                              0, 0, GuiWidth, GuiHeight, AllPlanes, ZPixmap);
    if (!image)
        return false;
    if (image->bits_per_pixel == 32 && image->byte_order == LSBFirst) {
        for (int y = 0; y < GuiHeight; y++)
            memcpy(pixels + y * GuiWidth, image->data + y * image->bytes_per_line,
                   GuiWidth * sizeof(*pixels));
    } else {
        for (int y = 0; y < GuiHeight; y++)
            for (int x = 0; x < GuiWidth; x++)
                pixels[y * GuiWidth + x] = (uint32_t)XGetPixel(image, x, y);
    }
    XDestroyImage(image);
    return true;
}

void gui_key(enum GuiApp app, unsigned int code, int value)
{
    Display *display = sessions[app].display;
    if (!display || code > 247)
        return;
    if (value == 2)
        XTestFakeKeyEvent(display, code + 8, False, CurrentTime);
    XTestFakeKeyEvent(display, code + 8, value != 0, CurrentTime);
    XFlush(display);
}

void gui_pointer(enum GuiApp app, int x, int y)
{
    Display *display = sessions[app].display;
    if (display && x >= 0 && x < GuiWidth && y >= 0 && y < GuiHeight) {
        XTestFakeMotionEvent(display, -1, x, y, CurrentTime);
        XFlush(display);
    }
}

void gui_button(enum GuiApp app, unsigned int button, bool pressed)
{
    Display *display = sessions[app].display;
    if (display) {
        XTestFakeButtonEvent(display, button, pressed, CurrentTime);
        XFlush(display);
    }
}

void gui_stop(void)
{
    for (size_t i = 0; i < GuiCount; i++) {
        struct Session *session = &sessions[i];
        if (session->display)
            XCloseDisplay(session->display);
        if (session->child)
            kill(-session->child, SIGTERM);
    }
    for (int n = 0; n < 30; n++) {
        bool running = false;
        for (size_t i = 0; i < GuiCount; i++) {
            struct Session *session = &sessions[i];
            if (session->child && waitpid(session->child, NULL, WNOHANG) == session->child)
                session->child = 0;
            running |= session->child != 0;
        }
        if (!running)
            break;
        nanosleep(&(struct timespec){.tv_nsec = 100000000}, NULL);
    }
    for (size_t i = 0; i < GuiCount; i++) {
        struct Session *session = &sessions[i];
        if (session->child)
            kill(-session->child, SIGKILL);
        if (session->server)
            kill(-session->server, SIGTERM);
    }
}
