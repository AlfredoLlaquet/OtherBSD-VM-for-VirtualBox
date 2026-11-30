# Run inside the disposable DragonFly helper. Only the serial-numbered blank SATA disk is formatted.
set -eu
export PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin
disk=
for node in /dev/da[0-9]; do
    [ -c "$node" ] || continue
    if camcontrol inquiry "${node#/dev/}" -S 2>/dev/null | grep -Fq OtherBSDTarget; then
        disk=${node#/dev/}
        break
    fi
done
if [ -z "$disk" ] && [ -L /dev/serno/OtherBSDTarget ]; then
    disk=$(basename "$(readlink /dev/serno/OtherBSDTarget)")
fi
case "$disk" in da[0-9]) ;; *) camcontrol devlist; ls -l /dev/serno; exit 1 ;; esac
test ! -e "/dev/${disk}s1"
fdisk -IB "/dev/$disk"
disklabel -r -w -B "/dev/${disk}s1" auto
disklabel -r "${disk}s1" | sed -E '/^[[:space:]]*[abd]:/d' > /tmp/otherbsd.label
cat >> /tmp/otherbsd.label <<'LABEL'
  a: 1G 0 4.2BSD
  b: 2G * swap
  d: * * HAMMER2
LABEL
disklabel -R -r "${disk}s1" /tmp/otherbsd.label
newfs "/dev/${disk}s1a"
newfs_hammer2 -L ROOT "/dev/${disk}s1d"
mkdir -p /tmp/target /tmp/source
mount_hammer2 "/dev/${disk}s1d@ROOT" /tmp/target
mkdir -p /tmp/target/boot
mount "/dev/${disk}s1a" /tmp/target/boot
mount_cd9660 /dev/cd0 /tmp/source
root=/tmp/target
cpdup -o /tmp/source/boot "$root/boot"
cpdup -o /tmp/source "$root"
test -d "$root/etc.hdd"
mv "$root/etc" "$root/etc.live"
mv "$root/etc.hdd" "$root/etc"
pwd_mkdb -p -d "$root/etc" "$root/etc/master.passwd"
if pw -V "$root/etc" usershow installer >/dev/null 2>&1; then pw -V "$root/etc" userdel installer; fi
printf 'vfs.root.mountfrom="hammer2:da0s1d"\n' > "$root/boot/loader.conf"
printf '/dev/da0s1a /boot ufs rw 1 1\n/dev/da0s1b none swap sw 0 0\n/dev/da0s1d / hammer2 rw 1 1\n' > "$root/etc/fstab"
dhclient em0 || true
cp -L /etc/resolv.conf "$root/etc/resolv.conf"
mount -t devfs devfs "$root/dev"
chroot "$root" /bin/sh -c '
    conf=/usr/local/etc/pkg/repos/df-latest.conf
    if [ ! -f "$conf" ] && [ -f "$conf.sample" ]; then cp "$conf.sample" "$conf"; fi
'
sh /tmp/otherbsd/display.sh "$root" dragonfly
chroot "$root" /bin/sh -s dragonfly < /tmp/otherbsd/xfce.sh
umount "$root/dev"
umount "$root/boot"
umount "$root"
