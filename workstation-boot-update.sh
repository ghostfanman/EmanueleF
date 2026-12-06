#!/usr/bin/env bash
set -euo pipefail

if (( EUID != 0 )); then
    printf '%s\n' 'Bitte das Skript mit sudo starten.' >&2
    exit 1
fi

. /etc/os-release
if [[ ${ID:-} != fanizzae || ${VARIANT_ID:-} != workstation ]]; then
    printf '%s\n' 'Dieses Update ist für FanizzaE Arbeitsplatz vorgesehen.' >&2
    exit 1
fi

cd "$(dirname "$0")"
if [[ ! -x /usr/bin/cinnamon-session-cinnamon ]]; then
    apt-get update
    apt-get install -y --no-install-recommends cinnamon-core
fi
if [[ $(dpkg-query -W -f='${db:Status-Status}' google-chrome-stable 2>/dev/null) != installed ]]; then
    if ! apt-get install -y --no-install-recommends ./google-chrome.deb; then
        apt-get update
        apt-get install -y --no-install-recommends ./google-chrome.deb
    fi
fi
update-alternatives --set x-www-browser /usr/bin/google-chrome-stable
for file in etc/default/grub.d/60-fanizzae.cfg etc/plymouth/plymouthd.conf; do
    if [[ -f /$file && ! -e /$file.vor-emanuelef ]]; then
        cp -a "/$file" "/$file.vor-emanuelef"
    fi
    install -Dm644 "$file" "/$file"
done
theme=usr/share/plymouth/themes/emanuelef
install -Dm644 -t "/$theme" "$theme"/*
grub_theme=usr/share/grub/themes/emanuelef
install -Dm644 -t "/$grub_theme" "$grub_theme"/*
# EmanueleF look: themes, icons, login screen, terminal colours and defaults.
cp -a --no-preserve=ownership usr/share/themes/EmanueleF usr/share/themes/FanizzaE /usr/share/themes/
cp -a --no-preserve=ownership usr/share/icons/EmanueleF usr/share/icons/Papirus usr/share/icons/Papirus-Dark /usr/share/icons/
cp -a --no-preserve=ownership usr/share/icons/hicolor /usr/share/icons/
cp -a --no-preserve=ownership usr/share/doc/papirus-icon-theme /usr/share/doc/
for icons in EmanueleF Papirus Papirus-Dark hicolor; do
    gtk-update-icon-cache -q -f -t "/usr/share/icons/$icons" || true
done
install -Dm644 usr/share/glib-2.0/schemas/90_emanuelef.gschema.override /usr/share/glib-2.0/schemas/90_emanuelef.gschema.override
glib-compile-schemas /usr/share/glib-2.0/schemas
install -Dm644 usr/share/lightdm/lightdm-gtk-greeter.conf.d/90_emanuelef.conf /usr/share/lightdm/lightdm-gtk-greeter.conf.d/90_emanuelef.conf
install -Dm644 etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-terminal.xml /etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-terminal.xml
install -Dm644 usr/share/backgrounds/fanizzae/Anmeldung.png /usr/share/backgrounds/fanizzae/Anmeldung.png
install -Dm644 etc/os-release /etc/os-release
wallpaper=usr/share/backgrounds/fanizzae/Arbeitsplatz.png
install -Dm644 "$wallpaper" "/$wallpaper"
install -Dm644 etc/xdg/autostart/fanizzae-desktop.desktop /etc/xdg/autostart/fanizzae-desktop.desktop
install -Dm644 etc/lightdm/lightdm.conf.d/90-emanuelef.conf /etc/lightdm/lightdm.conf.d/90-emanuelef.conf
if grep -Eq '^[[:space:]]*user-session[[:space:]]*=[[:space:]]*xfce[[:space:]]*$' /etc/lightdm/lightdm.conf; then
    sed -i.vor-emanuelef -E 's/^[[:space:]]*user-session[[:space:]]*=[[:space:]]*xfce[[:space:]]*$/user-session=cinnamon/' /etc/lightdm/lightdm.conf
fi
install -Dm755 -t /usr/local/bin usr/local/bin/{fanizzae-desktop,fanizzae-panel,fanizzae-cinnamon,sysmon,btop,ollama}
install -Dm644 usr/local/lib/fanizzae/systemmonitor.py /usr/local/lib/fanizzae/systemmonitor.py
install -Dm644 usr/share/applications/emanuelef-systemmonitor.desktop /usr/share/applications/emanuelef-systemmonitor.desktop
install -Dm644 usr/share/doc/btop/copyright /usr/share/doc/btop/copyright
cp -a --no-preserve=ownership usr/share/btop /usr/share/
cp -a --no-preserve=ownership opt/emanuelef /opt/
cp -a --no-preserve=ownership usr/local/bin/{codex,claude} /usr/local/bin/
install -Dm755 usr/local/lib/fanizzae/ollama-models /usr/local/lib/fanizzae/ollama-models
cp -a --no-preserve=ownership usr/local/lib/ollama /usr/local/lib/
install -Dm644 etc/systemd/system/ollama.service /etc/systemd/system/ollama.service
systemctl daemon-reload
systemctl enable ollama.service
systemctl restart ollama.service
update-initramfs -u -k all
update-grub
printf '%s\n' 'Update installiert. Starte EmanueleF neu, um das neue Startlogo und das neue Design zu sehen.'
