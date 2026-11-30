# Install native Xorg input drivers on the archived disk's disposable copy.
set -eu
export PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin
. /tmp/otherbsd/dragonfly-target.sh
root=/tmp/target
test -c "/dev/${disk}s1d"
mkdir -p "$root"
mount_hammer2 "/dev/${disk}s1d@ROOT" "$root"
grep -qx 'hostname="dragonfly"' "$root/etc/rc.conf"
test -x "$root/usr/local/bin/xfce4-panel"
sh /tmp/otherbsd/display.sh "$root" dragonfly
mount -t devfs devfs "$root/dev"
dhclient em0 || true
cp -L /etc/resolv.conf "$root/etc/resolv.conf"
chroot "$root" /usr/local/sbin/pkg install -y xf86-input-libinput xf86-input-evdev
chroot "$root" /usr/local/sbin/pkg clean -ay
sync
umount "$root/dev"
umount "$root"
