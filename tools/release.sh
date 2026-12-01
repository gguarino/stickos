#!/bin/sh
# Builds the release packages from images/ and sd/ into out/release:
#   stickos-VERSION-sd.zip    to unzip on the microSD card (OS, Linux 6.18, languages, folders)
#   stickos-VERSION-boot.zip  stickinit + mkboot.py + flash.sh, to install StickOS on the stick
#   SHA256SUMS
set -e
cd "$(dirname "$0")/.."
V=$(sed -n 's/^#define VERSION *"\(.*\)"/\1/p' ui/stickui.c)
O=out/release
(cd images && sha256sum -c --quiet SHA256SUMS)
rm -rf $O && mkdir -p $O/sd $O/stickos-$V-boot

# SD card: the template (without BIOS/ROMs) + the images
cp -r sd/. $O/sd/
find $O/sd/bios $O/sd/roms -type f ! -name '_README.txt' -delete
cp images/system.sqfs $O/sd/stickos/
mkdir -p $O/sd/stickos/kernel
cp images/kernel/zImage images/kernel/stick.dtb images/kernel/initrd $O/sd/stickos/kernel/
: > $O/sd/stickos/kernel/always              # Linux 6.18 at every start (delete it for the stock kernel)

# boot partition tools
cp images/stickinit tools/mkboot.py tools/flash.sh $O/stickos-$V-boot/
chmod 755 $O/stickos-$V-boot/stickinit $O/stickos-$V-boot/flash.sh
cat > $O/stickos-$V-boot/README.txt <<EOT
StickOS $V - files to install StickOS on the SEGAM M8 V5.0 stick.
Full guide: https://github.com/gguarino/stickos#install-with-the-ready-images

  stickinit   new /init of the boot partition (static ARM binary)
  mkboot.py   builds boot_stickos.img from the backup of YOUR stick's boot partition
  flash.sh    backup / install / restore with rkdeveloptool (writes only the boot partition)

  ./flash.sh backup ~/m8-backup
  python3 mkboot.py ~/m8-backup/boot.img stickinit boot_stickos.img
  ./flash.sh install boot_stickos.img ~/m8-backup/boot.img
  ./flash.sh restore ~/m8-backup/boot.img       (back to the stock system)
EOT

(cd $O/sd && TZ=UTC find . -exec touch -h -d '2026-01-01 00:00' {} + && zip -q -X -r ../stickos-$V-sd.zip stickos roms bios)
(cd $O && TZ=UTC find stickos-$V-boot -exec touch -d '2026-01-01 00:00' {} + && zip -q -X -r stickos-$V-boot.zip stickos-$V-boot)
rm -rf $O/sd $O/stickos-$V-boot
(cd $O && sha256sum stickos-$V-sd.zip stickos-$V-boot.zip > SHA256SUMS && cat SHA256SUMS)
ls -l $O
