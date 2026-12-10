#!/bin/bash
# usage: build_usb.sh <installer tree> <disk> <expected media name>   ERASES the disk
set -euo pipefail
T=$1; W=$2; NAME=$3; V=/Volumes/DEBIAN
diskutil info "$W" | grep -F "$NAME" >/dev/null || { echo "wrong disk"; exit 1; }
diskutil info "$W" | grep -E 'Removable Media: +Removable' >/dev/null || { echo "not removable"; exit 1; }
find "$T" -name '*nvidia*' -delete
[ -L "$T/debian" ] && rm "$T/debian"
test -s "$T/chromebook/authorized_keys"; grep -q 'Chromebook install' "$T/boot/grub/grub.cfg"
diskutil eraseDisk FAT32 DEBIAN MBRFormat "/dev/$W"
touch $V/.metadata_never_index
export COPYFILE_DISABLE=1
time rsync -rL "$T/" $V/
sync
find $V -name '._*' -not -path '*/.*/*' -delete || true
diskutil unmountDisk "$W"; diskutil mountDisk "$W"   # drop cache so the check reads the stick
echo "checking every file"
(cd "$T" && find -L . -type f -print0 | xargs -0 shasum -a 256) > "${T%/}.sha256"
(cd $V && shasum -a 256 -c --quiet "${T%/}.sha256")
echo "VERIFIED $(wc -l < "${T%/}.sha256") files"; ls -a $V $V/dists $V/chromebook
diskutil eject "$W"; echo ALL_DONE
