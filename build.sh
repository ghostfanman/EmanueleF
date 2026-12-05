#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
./hardware/build-images
images=$(realpath build/workstation-cache/current-hardware/classic)
work=$(mktemp -d "$PWD/build/classic.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
iso="$work/iso"
overlay="$work/overlay"
mkdir -p "$iso/boot/grub" "$iso/classic" "$overlay/usr/bin" "$overlay/usr/local/sbin" \
    "$overlay/etc/systemd/system/multi-user.target.wants"
./hardware/copy-image "$images" "$iso/classic"
python3 workstation-art.py --classic "$overlay/usr/share/backgrounds/fanizzae/klassik.bgrx"
python3 font.py > "$work/font.h"
gcc -std=c17 -O2 -Wall -Wextra -Wpedantic -Werror -I"$work" desktop.c gui.c \
    -o "$overlay/usr/bin/desktop" -lX11 -l:libXtst.so.6
install -m 755 app-session "$overlay/usr/bin/"
install -m 755 init "$overlay/usr/local/sbin/fanizzae-classic"
install -m 755 installer "$overlay/usr/local/sbin/fanizzae-installer"
install -m 644 hardware/classic-desktop.service "$overlay/etc/systemd/system/fanizzae-classic.service"
ln -s ../fanizzae-classic.service "$overlay/etc/systemd/system/multi-user.target.wants/fanizzae-classic.service"
ln -s /dev/null "$overlay/etc/systemd/system/getty@tty1.service"
install -Dm644 hardware/classic-network.rules "$overlay/etc/polkit-1/rules.d/49-fanizzae-network.rules"
./hardware/install-support "$overlay"
printf 'PRETTY_NAME="FanizzaE Klassik 0.4"\nNAME="FanizzaE"\nID=fanizzae\nID_LIKE=debian\nVERSION_ID=0.4\nVERSION_CODENAME=trixie\nVARIANT="Klassik"\nVARIANT_ID=classic\n' > "$overlay/etc/os-release"
printf 'fanizzae\n' > "$overlay/etc/hostname"
install -Dm644 workstation/etc/default/grub.d/60-fanizzae.cfg "$overlay/etc/default/grub.d/60-fanizzae.cfg"
mksquashfs "$overlay" "$iso/classic/zz-fanizzae.squashfs" -noappend -all-root -no-progress
printf 'filesystem.squashfs\nzz-fanizzae.squashfs\n' > "$iso/classic/fanizzae.module"
touch "$iso/boot/fanizzae-release"
cp live.cfg "$iso/boot/grub/grub.cfg"
cp installed.cfg "$iso/boot/installed.cfg"
grub-mkrescue -o "$work/FanizzaE-Klassik-0.4-amd64.iso" "$iso" -volid FANIZZAE -iso-level 3
mv "$work/FanizzaE-Klassik-0.4-amd64.iso" build/FanizzaE-Klassik-0.4-amd64.iso
