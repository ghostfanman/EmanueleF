#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

storage=()
network=(-nic user,model=virtio-net-pci)
mode=live
while [[ $# -gt 0 ]]; do
    case "$1" in
      --ram|--install|--installed)
        [[ $mode == live ]] || { echo "Nur einen Startmodus waehlen." >&2; exit 2; }
        mode=${1#--} ;;
      --offline) network=(-nic none) ;;
      *) break ;;
    esac
    shift
done
boot=(-cdrom build/FanizzaE-Klassik-0.4-amd64.iso -boot d)
if [[ $mode == install || $mode == installed ]]; then
    system_disk=state/system.qcow2
    if [[ $mode == install && ! -e $system_disk && ! -L $system_disk ]]; then
        mkdir -p state
        (
            umask 077
            temp=$(mktemp state/system.XXXXXXXX)
            trap 'unlink -- "$temp"' EXIT
            qemu-img create -q -f qcow2 "$temp" 8G
            ln -T -- "$temp" "$system_disk" || [[ -f $system_disk ]]
        )
    fi
    if [[ ! -f $system_disk || -L $system_disk ]]; then
        echo "Die virtuelle Systemfestplatte fehlt. Zuerst --install verwenden." >&2
        exit 1
    fi
    storage=(-drive "file=$system_disk,format=qcow2,if=virtio")
    if [[ $mode == installed ]]; then boot=(-boot c); fi
elif [[ $mode == live ]]; then
    disk=${FANIZZAE_DISK:-${EMAFAN_DISK:-"$PWD/state/data.img"}}
    if [[ ! -e $disk && ! -L $disk ]]; then
        mkdir -p -- "$(dirname "$disk")"
        (
            umask 077
            temp=$(mktemp -- "${disk}.XXXXXXXX")
            trap 'unlink -- "$temp"' EXIT
            truncate -s 128M -- "$temp"
            mke2fs -q -t ext4 -L FANIZZAE_DATA "$temp"
            if ! ln -T -- "$temp" "$disk" && [[ ! -f $disk ]]; then
                exit 1
            fi
        )
    fi
    if [[ ! -f $disk || -L $disk ]]; then
        echo "Die Datendatei muss eine regulaere Datei sein: $disk" >&2
        exit 1
    fi
    disk=$(realpath -- "$disk")
    escaped=${disk//,/,,}
    storage=(-drive "file=$escaped,format=raw,if=none,id=fanizzae-data,cache=writeback"
             -device "virtio-blk-pci,drive=fanizzae-data,serial=fanizzae-data")
fi

exec qemu-system-x86_64 -machine accel=kvm:tcg -m 2048 "${network[@]}" \
    "${boot[@]}" "${storage[@]}" "$@"
