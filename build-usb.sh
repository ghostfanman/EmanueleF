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
install -Dm644 "$overlay/$branding/fanizzae-icon.png" "$overlay/usr/share/icons/hicolor/128x128/apps/fanizzae.png"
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
# Reuse the Plymouth script's password and status handling with our artwork.
theme=usr/share/plymouth/themes/emanuelef
upstream_theme=usr/share/plymouth/themes/ceratopsian
mkdir -p "$overlay/$theme"
for asset in password_dot.png password_dot16.png password_field.png password_field16.png; do
    unsquashfs -cat "$tree/live/filesystem.squashfs" "$upstream_theme/$asset" > "$overlay/$theme/$asset"
done
unsquashfs -cat "$tree/live/filesystem.squashfs" "$upstream_theme/ceratopsian.plymouth" |
    sed 's/Name=.*/Name=EmanueleF/; s/Description=.*/Description=EmanueleF/; s/ceratopsian/emanuelef/g' > "$overlay/$theme/emanuelef.plymouth"
unsquashfs -cat "$tree/live/filesystem.squashfs" "$upstream_theme/ceratopsian.script" |
    sed 's/logoscale = 0.1;/logoscale = 0.55;/;
         s/dim.logo.x = 0.01\*x0;/dim.logo.x = (x0 - dim.logo.xsize) \/ 2;/;
         s/dim.logo.y = 0.99\*y0 - dim.logo.ysize;/dim.logo.y = (y0 - dim.logo.ysize) \/ 2;/' > "$overlay/$theme/emanuelef.script"
python3 workstation-art.py --boot "$overlay/$theme"
./workstation-tools.sh "$cache/terminal-tools" "$overlay" "$edition"
if [[ $edition == personal ]]; then
    cp workstation-boot-update.sh "$overlay/"
    cp --reflink=auto "$chrome_package" "$work/google-chrome.deb"
    tar -I 'zstd -T4 -3' -cf "$work/EmanueleF-Cinnamon-Update.tar.zst" -C "$overlay" workstation-boot-update.sh \
        etc/default/grub.d/60-fanizzae.cfg etc/plymouth/plymouthd.conf "$theme" \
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
    sed -E '/^[[:space:]]*(productName|shortProductName|versionedName|shortVersionedName|bootloaderEntryName):/s/:.*/: EmanueleF/; /^[[:space:]]*(version|shortVersion):/s/:.*/: "1.0"/; s/"debian-logo.png"/"fanizzae-icon.png"/; s/"welcome.png"/"fanizzae-welcome.png"/; s/#26475b/#1c2426/; s/#265370/#a9f2d7/; s/#fbfbfb/#12251e/; /^[[:space:]]*(donateUrl|productUrl|supportUrl|knownIssuesUrl|releaseNotesUrl):/d' > "$overlay/$brand"
unsquashfs -cat "$tree/live/filesystem.squashfs" "$branding/show.qml" | \
    sed 's/slide1.png/fanizzae-welcome.png/g; s/Welcome to Debian GNU\/Linux\./Willkommen bei EmanueleF./; s/The rest of the installation is automated and should complete in a few minutes\./Die Installation läuft./' > "$overlay/$branding/show.qml"
mksquashfs "$overlay" "$tree/live/zz-fanizzae.squashfs" -noappend -all-root -no-progress -comp zstd -Xcompression-level 3
cp workstation.cfg "$tree/boot/grub/grub.cfg"
grub-mkrescue -o "$work/$iso" "$tree" -volid FANIZZAE_1_0 -iso-level 3
(cd "$work" && sha256sum "$iso" > "$iso.sha256")
mv "$work/$iso" "$work/$iso.sha256" build/
if [[ $edition == personal ]]; then
    mv "$work/EmanueleF-Cinnamon-Update.tar.zst" build/
fi
