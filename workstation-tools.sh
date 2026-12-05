#!/usr/bin/env bash
set -euo pipefail

cache=$1
overlay=$2
edition=${3:-personal}
codex_version=0.174.0
claude_version=2.1.337
codex_asset=codex-package-x86_64-unknown-linux-musl.tar.gz

download() {
    local url=$1 checksum=$2 destination=$3
    if ! printf '%s  %s\n' "$checksum" "$destination" | sha256sum --check --status; then
        curl --fail --location --silent --show-error --retry 2 -o "$destination.part" "$url"
        printf '%s  %s\n' "$checksum" "$destination.part" | sha256sum --check
        mv "$destination.part" "$destination"
    fi
}

mkdir -p "$cache" "$overlay/opt/emanuelef/codex" "$overlay/usr/local/bin"
exec 8>"$cache/downloads.lock"
flock 8
if [[ ! -x "$cache/codex-$codex_version/bin/codex" ]]; then
    download "https://github.com/openai/codex/releases/download/rust-v$codex_version/$codex_asset" \
        c354d08714521549f1b7f68de00c1eceab1672ef621f421e803ba056a7a51013 "$cache/$codex_asset"
    extracted=$(mktemp -d "$cache/codex.XXXXXXXX")
    tar -xzf "$cache/$codex_asset" -C "$extracted"
    manifest=$(find "$extracted" -name codex-package.json -print -quit)
    test -n "$manifest"
    test -x "${manifest%/*}/bin/codex"
    mv "${manifest%/*}" "$cache/codex-$codex_version"
fi
cp -a "$cache/codex-$codex_version/." "$overlay/opt/emanuelef/codex/"
ln -s ../../../opt/emanuelef/codex/bin/codex "$overlay/usr/local/bin/codex"
if [[ $edition == personal ]]; then
    download "https://downloads.claude.ai/claude-code-releases/$claude_version/linux-x64/claude" \
        e102f5752019657477a0f39f9c8eed2bab7bf99e6adbbe4be10f939a8990e282 "$cache/claude-$claude_version"
    install -m755 "$cache/claude-$claude_version" "$overlay/opt/emanuelef/claude"
    ln -s ../../../opt/emanuelef/claude "$overlay/usr/local/bin/claude"
fi

download https://deb.debian.org/debian/pool/main/b/btop/btop_1.3.2-0.1_amd64.deb \
    8a36a753580e57877cc6abd674e394ff395030dec7075871974e97cb9f18b626 "$cache/btop.deb"
btop_files=$(mktemp -d)
trap 'find "$btop_files" -depth -delete' EXIT
dpkg-deb -x "$cache/btop.deb" "$btop_files"
install -m755 "$btop_files/usr/bin/btop" "$overlay/usr/local/bin/btop"
cp -a "$btop_files/usr/share/btop" "$overlay/usr/share/"
install -Dm644 "$btop_files/usr/share/doc/btop/copyright" "$overlay/usr/share/doc/btop/copyright"

ollama_version=0.40.21
ollama_release="$cache/ollama-$ollama_version"
if [[ ! -x "$ollama_release/bin/ollama" ]]; then
    ollama_asset=ollama-linux-amd64.tar.zst
    download "https://github.com/ollama/ollama/releases/download/v$ollama_version/$ollama_asset" \
        cd138f8e33433ad7d5c227859e7dc04f6333e69fb1ad1729da5d972602064d7b "$cache/$ollama_asset"
    extracted=$(mktemp -d "$cache/ollama.XXXXXXXX")
    tar --zstd -xf "$cache/$ollama_asset" -C "$extracted" \
        --exclude='lib/ollama/cuda*' --exclude='lib/ollama/vulkan' --exclude='lib/ollama/rocm'
    test -x "$extracted/bin/ollama"
    mv "$extracted" "$ollama_release"
fi
install -m755 "$ollama_release/bin/ollama" "$overlay/usr/local/bin/ollama"
mkdir -p "$overlay/usr/local/lib/ollama"
cp -a "$ollama_release/lib/ollama/." "$overlay/usr/local/lib/ollama/"

if [[ $edition == --public ]]; then
    exit 0
fi

registry=https://registry.ollama.ai/v2/huihui_ai/qwen3.5-abliterated
model_manifest=manifests/registry.ollama.ai/huihui_ai/qwen3.5-abliterated/9b
model_digest=92a443adb124f5e805bbdee23fdb38fcd22a7bf00a1016b53f764e741369c600
model_cache="$cache/ollama-models"
model_overlay="$overlay/opt/emanuelef/models"
mkdir -p "$model_cache/blobs" "$model_overlay/blobs"
download "$registry/manifests/9b" "$model_digest" "$model_cache/9b.manifest"
install -Dm644 "$model_cache/9b.manifest" "$model_overlay/$model_manifest"
digests=$(python3 - "$model_cache/9b.manifest" <<'PY'
import json
import re
import sys

with open(sys.argv[1], encoding="utf-8") as file:
    manifest = json.load(file)
for layer in [manifest["config"], *manifest["layers"]]:
    digest = layer["digest"]
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError(f"Invalid digest: {digest}")
    print(digest.removeprefix("sha256:"))
PY
)
for digest in $digests; do
    blob="$model_cache/blobs/sha256-$digest"
    download "$registry/blobs/sha256:$digest" "$digest" "$blob"
    cp --reflink=auto "$blob" "$model_overlay/blobs/"
done
