"""Assemble the small boot environment for installation of Klassik."""
from pathlib import Path
import re
import shutil
import subprocess
import sys

root = Path(sys.argv[1])
for directory in ("dev", "proc", "sys", "tmp", "target", "media", "run", "etc", "bin"):
    (root / directory).mkdir(parents=True, exist_ok=True)

def copy(source, destination=None):
    source = Path(source)
    target = root / str(destination or source).lstrip("/")
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, target, symlinks=True)
    else:
        shutil.copy2(source, target)

copy(shutil.which("busybox"), "/bin/busybox")
for applet in subprocess.check_output(["busybox", "--list"], text=True).splitlines():
    if applet != "busybox":
        (root / "bin" / applet).symlink_to("busybox")
for name in ("unsquashfs", "mountpoint", "sfdisk", "blkid", "mkfs.fat", "mkfs.ext4", "grub-install", "grub-bios-setup",
             "grub-mkimage", "grub-probe", "grub-mkrelpath"):
    source = shutil.which(name)
    if not source:
        sys.exit(f"Fehlendes Build-Werkzeug: {name}")
    copy(source)
    output = subprocess.check_output(["ldd", source], text=True)
    for dependency in re.findall(r"(?:=>\s*|^\s*)(/\S+)\s+\(0x", output, re.MULTILINE):
        copy(dependency)
for path in ("/usr/lib/grub/i386-pc", "/usr/lib/grub/x86_64-efi",
             "/usr/share/grub/unicode.pf2", "/etc/mke2fs.conf"):
    copy(path)
(root / "etc/mtab").symlink_to("/proc/self/mounts")
copy("disk-init", "/init")
copy("installer", "/bin/installer")
