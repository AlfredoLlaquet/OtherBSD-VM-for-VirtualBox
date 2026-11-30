# Runs inside a disposable FreeBSD cloud VM. ada0 belongs to the helper.
set -eu
set -o pipefail
test "$(diskinfo -s /dev/ada1)" = OtherBSDTarget
test ! -e /dev/ada1p1
cd /tmp
mkdir -p /media/input /mnt/disk /mnt/esp
for device in /dev/cd[0-9]; do
    mount_cd9660 "$device" /media/input || continue
    if [ -f /media/input/rootfs.uzip ] || [ -d /media/input/usr/freebsd-dist ] || [ -d /media/input/usr/midnightbsd-dist ]; then break; fi
    umount /media/input
done
mount | grep -F ' on /media/input '
gpart create -s gpt ada1
gpart add -a 4k -s 512k -t freebsd-boot ada1
gpart add -a 1m -s 128m -t efi ada1
gpart add -a 1m -t freebsd-ufs -l otherbsdroot ada1
newfs -U -L OtherBSD /dev/ada1p3
mount /dev/ada1p3 /mnt/disk
root=/mnt/disk
case "$edition" in
nextbsd|gershwin)
    src=$(mdconfig -a -t vnode -o readonly -f /media/input/rootfs.uzip)
    kldload geom_uzip 2>/dev/null || true
    n=0
    while [ ! -c "/dev/$src.uzip" ] && [ "$n" -lt 30 ]; do n=$((n+1)); sleep 1; done
    mkdir /mnt/source
    mount -o ro "/dev/$src.uzip" /mnt/source
    (cd /mnt/source && tar cpf - .) | (cd "$root" && tar xpf -)
    umount /mnt/source
    mdconfig -d -u "${src#md}"
    ;;
midnightbsd|redbsd)
    dist=/media/input/usr/freebsd-dist
    [ "$edition" != midnightbsd ] || dist=/media/input/usr/midnightbsd-dist
    for set in base kernel; do
        archive="$dist/$set.txz"
        if [ "$edition" = redbsd ]; then
            archive="/tmp/$set.txz"
            fetch -qo "$archive" "https://download.freebsd.org/releases/amd64/amd64/15.1-RELEASE/$set.txz"
            expected=$(awk -v name="$set.txz" '$1 == name { print $2 }' "$dist/MANIFEST")
            test "$(sha256 -q "$archive")" = "$expected"
        fi
        test -s "$archive"
        tar -xpf "$archive" -C "$root"
    done
    ;;
esac
newfs_msdos -F 32 -c 1 /dev/ada1p2
mount_msdosfs /dev/ada1p2 /mnt/esp
mkdir -p /mnt/esp/EFI/BOOT
cp "$root/boot/loader.efi" /mnt/esp/EFI/BOOT/BOOTX64.EFI
umount /mnt/esp
if [ -f "$root/boot/gptboot" ] && [ -f "$root/boot/pmbr" ]; then
    gpart bootcode -b "$root/boot/pmbr" -p "$root/boot/gptboot" -i 1 ada1
fi
mount -t devfs devfs "$root/dev"
# Chroot before writing through the distribution's absolute /etc or /var symlinks.
chroot "$root" /bin/sh -eu <<'SYSTEM'
printf '/dev/gpt/otherbsdroot / ufs rw 1 1\n' > /etc/fstab
mkdir -p /boot/loader.conf.d
rm -f /boot/loader.conf.d/zz-live.conf
printf '\nvfs.root.mountfrom="ufs:/dev/gpt/otherbsdroot"\n' >> /boot/loader.conf
SYSTEM
case "$edition" in
nextbsd|gershwin)
    chroot "$root" /bin/sh -ec 'test -x /sbin/launchd; ls -d /System/Library/LaunchDaemons/*[Ww]indow*; ls -ld /Local/Users/* || true'
    ;;
redbsd|midnightbsd)
    if [ "$edition" = redbsd ]; then
        sh /tmp/otherbsd-recipe/redbrand.sh "$root" /media/input
        cp /tmp/otherbsd-recipe/red-background.sh "$root/root/otherbsd-red-background.sh"
    fi
    if [ "$edition" = midnightbsd ]; then
        # The firstboot wizard checks this receipt; the script below installs its desktop.
        touch "$root/etc/fbreceipt"
        cp "$root/boot/loader.conf" "$root/boot/loader.conf.otherbsd"
        printf 'boot_multicons="YES"\nboot_serial="YES"\nconsole="comconsole,efi"\n' >> "$root/boot/loader.conf"
    fi
    sh /tmp/otherbsd-recipe/display.sh "$root" "$edition"
    cp /tmp/otherbsd-recipe/xfce.sh "$root/root/otherbsd-xfce.sh"
    printf 'ifconfig_em0="SYNCDHCP"\nsshd_enable="NO"\n' >> "$root/etc/rc.conf"
    test ! -s "$root/etc/rc.local" || mv "$root/etc/rc.local" "$root/etc/rc.local.otherbsd-orig"
    cat > "$root/etc/rc.local" <<START
#!/bin/sh
(
    exec >/dev/ttyu0 2>&1
    echo Starting $edition desktop package installation
    /bin/sh -x /root/otherbsd-xfce.sh $edition </dev/null
    status=\$?
    if [ "\$status" -eq 0 ]; then
        rm -f /root/otherbsd-xfce.sh /etc/rc.local
        if [ -f /boot/loader.conf.otherbsd ]; then mv /boot/loader.conf.otherbsd /boot/loader.conf; fi
        if [ -e /etc/rc.local.otherbsd-orig ]; then mv /etc/rc.local.otherbsd-orig /etc/rc.local; fi
    fi
    echo "OTHERBSD_STAGE=\$status"
    sync
    /sbin/shutdown -p now
)
START
    chmod 755 "$root/etc/rc.local"
    ;;
esac
umount "$root/dev"
umount "$root"
