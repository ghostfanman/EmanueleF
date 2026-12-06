#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
cache="$PWD/build/workstation-cache"
mkdir -p "$cache"
base=debian-live-13.8.0-amd64-xfce.iso
./build.sh
edition=${1:-personal}
case "$edition" in
    personal) iso=FanizzaE-1.0-amd64.iso ;;
    --public) iso=EmanueleF-1.0-amd64.iso ;;
    *) printf 'Verwendung: %s [--public]\n' "$0" >&2; exit 2 ;;
esac
images=$(./hardware/build-workstation-layer "$cache" "$cache/current-hardware/workstation")
if [[ $edition == personal ]]; then
    chrome_deb=google-chrome-stable_158.0.8127.107-1_amd64.deb
    chrome_checksum=fad824640cf22c30d0107952e4fa725da307e249e3401ffce67106e9229d6c78
    chrome_package="$cache/chrome/$chrome_deb"
    mkdir -p "$cache/chrome"
    if ! printf '%s  %s\n' "$chrome_checksum" "$chrome_package" | sha256sum --check --status; then
        curl -fL --retry 2 -o "$chrome_package.part" "https://dl.google.com/linux/chrome/deb/pool/main/g/google-chrome-stable/$chrome_deb"
        printf '%s  %s\n' "$chrome_checksum" "$chrome_package.part" | sha256sum --check
        mv "$chrome_package.part" "$chrome_package"
    fi
    images=$(./hardware/build-workstation-layer "$cache" "$images" "$chrome_package")
fi
work=$(mktemp -d "$PWD/build/usb.XXXXXXXX")
cleanup() {
    find "$work" -type d -exec chmod u+w {} +
    rm -rf -- "$work"
}
trap cleanup EXIT
tree="$work/iso"
overlay="$work/overlay"
mkdir -p "$tree/boot/grub" "$overlay"
cp -a workstation/. "$overlay/"
./hardware/install-support "$overlay"
branding=etc/calamares/branding/debian
python3 workstation-art.py "$overlay/usr/share/backgrounds/fanizzae/Arbeitsplatz.png" "$overlay/$branding"
python3 workstation-art.py --icons "$overlay/usr/share/icons/hicolor"
python3 workstation-art.py --icons "$overlay/usr/share/icons/EmanueleF"
# Papirus icons from Debian trixie, with cyan folders as papirus-folders sets them.
papirus_deb=papirus-icon-theme_20250501-1_all.deb
papirus_checksum=a66fa824a217bcd7326d5adb8b910da99b621757603274001f1db01dd0d97a0b
papirus_package="$cache/papirus/$papirus_deb"
mkdir -p "$cache/papirus"
if ! printf '%s  %s\n' "$papirus_checksum" "$papirus_package" | sha256sum --check --status; then
    curl -fL --retry 2 -o "$papirus_package.part" "https://deb.debian.org/debian/pool/main/p/papirus-icon-theme/$papirus_deb"
    printf '%s  %s\n' "$papirus_checksum" "$papirus_package.part" | sha256sum --check
    mv "$papirus_package.part" "$papirus_package"
fi
dpkg-deb --fsys-tarfile "$papirus_package" | tar -x -C "$overlay" \
    ./usr/share/icons/Papirus ./usr/share/icons/Papirus-Dark ./usr/share/doc/papirus-icon-theme
find "$overlay/usr/share/icons/Papirus" "$overlay/usr/share/icons/Papirus-Dark" -type l -lname '*-blue*' |
    while IFS= read -r link; do
        target=$(readlink "$link")
        cyan=${target/-blue/-cyan}
        if [[ -e $(dirname "$link")/$cyan ]]; then ln -sfn "$cyan" "$link"; fi
    done
# hicolor keeps the cache of the base image; the new icons are found without it.
for icons in Papirus Papirus-Dark EmanueleF; do
    gtk-update-icon-cache -q -f -t "$overlay/usr/share/icons/$icons"
done
xorriso -abort_on FAILURE -osirrox on -indev "$cache/$base" \
    -extract /.disk "$tree/.disk" \
    -extract /dists "$tree/dists" -extract /pool "$tree/pool" \
    -extract /firmware "$tree/firmware"
chmod u+w "$tree/.disk" "$tree/.disk/info"
printf 'FanizzaE 1.0 amd64\n' > "$tree/.disk/info"
mkdir "$tree/live"
./hardware/copy-image "$images" "$tree/live"
xorriso -abort_on FAILURE -osirrox on -indev build/FanizzaE-Klassik-0.4-amd64.iso \
    -extract /boot/grub/grub.cfg "$tree/boot/grub/classic.cfg" \
    -extract /classic "$tree/classic" \
    -extract /boot/installed.cfg "$tree/boot/installed.cfg" \
    -extract /boot/fanizzae-release "$tree/boot/fanizzae-release"
ln -s . "$tree/debian"
printf 'filesystem.squashfs\nzz-fanizzae.squashfs\n' > "$tree/live/fanizzae.module"
# Calamares writes the installed sources.list with backports enabled. Keep the
# live configuration in that same file so the installed system has one entry.
mkdir -p "$overlay/etc/apt/sources.list.d"
for list in etc/apt/sources.list etc/apt/sources.list.d/fanizzae-backports.list; do
    unsquashfs -cat "$tree/live/filesystem.squashfs" "$list"
done > "$overlay/etc/apt/sources.list"
: > "$overlay/etc/apt/sources.list.d/fanizzae-backports.list"
# Use the localized XDG desktop when Xfce verifies the installer launcher.
launcher=usr/bin/add-calamares-desktop-icon
mkdir -p "$overlay/usr/bin"
unsquashfs -cat "$tree/live/filesystem.squashfs" "$launcher" | \
    sed 's|~/Desktop/calamares-install-debian.desktop|"$DESKTOP/calamares-install-debian.desktop"|g' > "$overlay/$launcher"
chmod 755 "$overlay/$launcher"
# Animated EmanueleF boot logo instead of the Debian Ceratopsian splash.
theme=usr/share/plymouth/themes/emanuelef
python3 workstation-art.py --boot "$overlay/$theme"
# The live initrd still carries Ceratopsian. A later cpio archive overrides it.
initrd_extra="$work/initrd-extra"
mkdir -p "$initrd_extra/usr/share/plymouth/themes"
cp -a "$overlay/$theme" "$initrd_extra/usr/share/plymouth/themes/"
install -Dm644 workstation/etc/plymouth/plymouthd.conf "$initrd_extra/etc/plymouth/plymouthd.conf"
(cd "$initrd_extra" && find . -mindepth 1 | LC_ALL=C sort | cpio -o -H newc -R 0:0 --quiet | zstd -q -19) >> "$tree/live/initrd.img"
# GRUB theme for the ISO menu and the installed system, fonts with umlauts.
grub_theme=usr/share/grub/themes/emanuelef
python3 workstation-art.py --grub "$overlay/$grub_theme"
dejavu=$(fc-match -f '%{file}' 'DejaVu Sans:style=Book')
grub_ranges=0x20-0x7E,0xA0-0x17F,0x2013-0x2027,0x2190-0x21FF,0x25A0-0x25FF
for size in 16 20; do
    grub-mkfont -r "$grub_ranges" -s "$size" -o "$overlay/$grub_theme/dejavu-sans-$size.pf2" "$dejavu"
done
grub-mkfont -b -r "$grub_ranges" -s 20 -o "$overlay/$grub_theme/dejavu-sans-bold-20.pf2" \
    "$(fc-match -f '%{file}' 'DejaVu Sans:style=Bold')"
grub-mkfont -r "$grub_ranges" -s 16 -o "$overlay/$grub_theme/dejavu-sans-mono-16.pf2" \
    "$(fc-match -f '%{file}' 'DejaVu Sans Mono:style=Book')"
mkdir -p "$tree/boot/grub/themes"
cp -a "$overlay/$grub_theme" "$tree/boot/grub/themes/"
# Cinnamon shell theme and desktop defaults for every new account.
upstream=$work/upstream
unsquashfs -q -d "$upstream" "$tree/live/filesystem.squashfs" usr/share/cinnamon/theme usr/share/glib-2.0/schemas \
    'usr/lib/x86_64-linux-gnu/libgtk-3.so.0.*'
python3 workstation-cinnamon-theme.py "$upstream/usr/share/cinnamon/theme" "$overlay/usr/share/themes/EmanueleF/cinnamon"
gresource extract "$upstream"/usr/lib/x86_64-linux-gnu/libgtk-3.so.0.* \
    /org/gtk/libgtk/theme/Adwaita/gtk-contained-dark.css > "$upstream/adwaita-dark.css"
python3 workstation-gtk-theme.py "$upstream/adwaita-dark.css" design/gtk-emanuelef.css \
    "$overlay/usr/share/themes/EmanueleF/gtk-3.0/gtk.css"
cp workstation/usr/share/glib-2.0/schemas/90_emanuelef.gschema.override "$upstream/usr/share/glib-2.0/schemas/"
glib-compile-schemas --strict --targetdir="$overlay/usr/share/glib-2.0/schemas" "$upstream/usr/share/glib-2.0/schemas"
./workstation-tools.sh "$cache/terminal-tools" "$overlay" "$edition"
if [[ $edition == personal ]]; then
    cp workstation-boot-update.sh "$overlay/"
    cp --reflink=auto "$chrome_package" "$work/google-chrome.deb"
    tar -I 'zstd -T4 -3' -cf "$work/EmanueleF-Cinnamon-Update.tar.zst" -C "$overlay" workstation-boot-update.sh \
        etc/default/grub.d/60-fanizzae.cfg etc/plymouth/plymouthd.conf "$theme" "$grub_theme" \
        usr/share/themes/EmanueleF usr/share/themes/FanizzaE usr/share/icons/EmanueleF \
        usr/share/icons/Papirus usr/share/icons/Papirus-Dark usr/share/doc/papirus-icon-theme \
        usr/share/icons/hicolor usr/share/glib-2.0/schemas/90_emanuelef.gschema.override \
        usr/share/lightdm/lightdm-gtk-greeter.conf.d/90_emanuelef.conf \
        etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-terminal.xml \
        usr/share/backgrounds/fanizzae/Anmeldung.png \
        etc/xdg/autostart/fanizzae-desktop.desktop etc/lightdm/lightdm.conf.d/90-emanuelef.conf \
        usr/local/bin/{fanizzae-desktop,fanizzae-panel,fanizzae-cinnamon,sysmon,btop,codex,claude,ollama} \
        usr/local/lib/fanizzae/systemmonitor.py usr/share/applications/emanuelef-systemmonitor.desktop \
        usr/local/lib/ollama usr/local/lib/fanizzae/ollama-models \
        etc/systemd/system/ollama.service etc/systemd/system/multi-user.target.wants/ollama.service \
        usr/share/backgrounds/fanizzae/Arbeitsplatz.png etc/os-release \
        usr/share/btop usr/share/doc/btop/copyright opt/emanuelef \
        -C "$work" google-chrome.deb
    rm "$overlay/workstation-boot-update.sh"
fi
for module in displaymanager welcome; do
    config=etc/calamares/modules/$module.conf
    unsquashfs -cat "$tree/live/filesystem.squashfs" "$config" > "$overlay/$config"
done
cat >> "$overlay/etc/calamares/modules/displaymanager.conf" <<'EOF'

defaultDesktopEnvironment:
  executable: "/usr/bin/cinnamon-session-cinnamon"
  desktopFile: "cinnamon"
EOF
sed -i -E 's/(requiredStorage:)[[:space:]]+[0-9.]+/\1 28/' "$overlay/etc/calamares/modules/welcome.conf"
# Apply the FanizzaE identity to the distribution installer.
brand=$branding/branding.desc
mkdir -p "$overlay/${brand%/*}"
unsquashfs -cat "$tree/live/filesystem.squashfs" "$brand" | \
    sed -E '/^[[:space:]]*(productName|shortProductName|versionedName|shortVersionedName|bootloaderEntryName):/s/:.*/: EmanueleF/; /^[[:space:]]*(version|shortVersion):/s/:.*/: "1.0"/; s/"debian-logo.png"/"fanizzae-icon.png"/; s/"welcome.png"/"fanizzae-welcome.png"/; s/#26475b/#0c1224/; s/#265370/#1677b0/; s/#fbfbfb/#ffffff/; /^[[:space:]]*(donateUrl|productUrl|supportUrl|knownIssuesUrl|releaseNotesUrl):/d' > "$overlay/$brand"
mksquashfs "$overlay" "$tree/live/zz-fanizzae.squashfs" -noappend -all-root -no-progress -comp zstd -Xcompression-level 3
cp workstation.cfg "$tree/boot/grub/grub.cfg"
grub-mkrescue -o "$work/$iso" "$tree" -volid FANIZZAE_1_0 -iso-level 3
(cd "$work" && sha256sum "$iso" > "$iso.sha256")
mv "$work/$iso" "$work/$iso.sha256" build/
if [[ $edition == personal ]]; then
    mv "$work/EmanueleF-Cinnamon-Update.tar.zst" build/
fi
