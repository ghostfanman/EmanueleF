"""Copy the X11 and Firefox runtime into the live image."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

root, packages = map(Path, sys.argv[1:])
firefox = Path("/usr/lib/firefox")
if not (firefox / "firefox-bin").is_file():
    sys.exit("Der Build braucht das native Firefox-Paket unter /usr/lib/firefox.")

def copy(source, target=None):
    source = Path(source)
    target = root / str(target or source).lstrip("/")
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, target, symlinks=True)
    else:
        shutil.copy2(source, target)

copy(firefox)
env = dict(os.environ, LD_LIBRARY_PATH=str(firefox), LC_ALL="C")
binaries = [root / "bin/desktop", firefox / "firefox-bin", firefox / "libxul.so",
            firefox / "libmozgtk.so", firefox / "libsoftokn3.so", firefox / "libfreeblpriv3.so"]
for name in ("Xvfb", "xterm"):
    source = packages / "usr/bin" / name
    copy(source, "/usr/bin/" + name)
    binaries.append(source)
for name in ("xkbcomp", "setxkbmap"):
    source = Path("/usr/bin") / name
    copy(source)
    binaries.append(source)
for name in ("libdbus-1.so.3", "libGL.so.1", "libEGL.so.1", "libpci.so.3",
             "libavcodec.so.60", "libnssckbi.so"):
    source = Path("/lib/x86_64-linux-gnu") / name
    if source.is_file():
        copy(source)
        binaries.append(source)
for binary in binaries:
    output = subprocess.check_output(["ldd", binary], text=True, env=env)
    if "not found" in output:
        sys.exit(f"Fehlende Bibliothek für {binary}:\n{output}")
    for path in re.findall(r"(?:=>\s*|^\s*)(/\S+)\s+\(0x", output, re.MULTILINE):
        if not path.startswith(str(firefox) + "/"):
            copy(path)
for directory in ("/usr/share/X11/xkb", "/usr/share/fonts/X11/misc",
                  "/usr/share/fonts/truetype/dejavu", "/usr/share/icons/Adwaita",
                  "/usr/share/icons/hicolor", "/usr/share/mime",
                  "/usr/share/fontconfig/conf.avail", "/etc/fonts/fonts.conf",
                  "/usr/share/glib-2.0/schemas"):
    copy(directory)
for source in ("/usr/share/terminfo/x/xterm", "/usr/share/terminfo/x/xterm-256color"):
    copy(source)

# Bundle the copyright notices for the distro packages represented in the image.
owners = set()
paths = []
for current, dirs, files in os.walk(root / "lib"):
    paths.extend("/usr/" + str((Path(current) / name).relative_to(root)) for name in files)
if paths:
    result = subprocess.run(["dpkg-query", "-S", *paths], capture_output=True, text=True)
    for line in result.stdout.splitlines():
        owners.update(line.split(": ", 1)[0].split(", "))
owners.update(("firefox", "x11-xkb-utils", "xfonts-base", "fonts-dejavu-core", "adwaita-icon-theme",
               "hicolor-icon-theme", "shared-mime-info", "fontconfig", "libglib2.0-0t64",
               "ca-certificates", "ncurses-base", "busybox-static"))
for package in sorted(owners):
    path = Path("/usr/share/doc") / package.split(":")[0] / "copyright"
    if path.is_file():
        copy(path)
for package in ("xterm", "xvfb"):
    source = packages / "usr/share/doc" / package / "copyright"
    if source.is_file():
        copy(source, "/usr/share/doc/" + package + "/copyright")
