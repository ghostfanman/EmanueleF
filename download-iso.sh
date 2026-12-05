#!/usr/bin/env bash
set -euo pipefail

release=https://github.com/ghostfanman/EmanueleF/releases/download/v1.0.0
iso=EmanueleF-1.0-amd64.iso
directory=${1:-EmanueleF-1.0}
mkdir -p "$directory"
cd "$directory"

curl --fail --location --retry 3 --silent --show-error -o "$iso.sha256" "$release/$iso.sha256"
if [[ -f $iso ]] && sha256sum --check --status "$iso.sha256"; then
    printf '%s bereits vorhanden und geprüft.\n' "$iso"
    exit 0
fi
if [[ -e $iso ]]; then
    printf '%s existiert bereits und hat eine andere Prüfsumme. Wähle ein anderes Zielverzeichnis.\n' "$iso" >&2
    exit 1
fi

part_list="$iso.parts.sha256"
curl --fail --location --retry 3 --silent --show-error -o "$part_list" "$release/$part_list"
parts=()
while read -r checksum part; do
    if [[ ! $checksum =~ ^[0-9a-f]{64}$ || ! $part =~ ^EmanueleF-1\.0-amd64\.iso\.[0-9]{3}$ ]]; then
        printf 'Ungültiger Eintrag in der Teileliste.\n' >&2
        exit 1
    fi
    if [[ ! -f $part ]] || ! printf '%s  %s\n' "$checksum" "$part" | sha256sum --check --status; then
        curl --fail --location --retry 3 --continue-at - -o "$part.partial" "$release/$part"
        printf '%s  %s\n' "$checksum" "$part.partial" | sha256sum --check
        mv "$part.partial" "$part"
    fi
    parts+=("$part")
done < "$part_list"
test "${#parts[@]}" -gt 0
cat "${parts[@]}" > "$iso.partial"
read -r checksum _ < "$iso.sha256"
printf '%s  %s\n' "$checksum" "$iso.partial" | sha256sum --check
mv "$iso.partial" "$iso"
printf 'ISO fertig und geprüft.\n'
