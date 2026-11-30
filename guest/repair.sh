# The FreeBSD helper modifies a newly converted copy of the exact archived VDI.
set -eu
test "$(diskinfo -s /dev/ada1)" = OtherBSDTarget
test -c /dev/ada1p3
mkdir -p /mnt/disk
mount /dev/ada1p3 /mnt/disk
grep -qx "hostname=\"$edition\"" /mnt/disk/etc/rc.conf
test -x /mnt/disk/usr/local/bin/xfce4-panel
test -f /mnt/disk/usr/local/lib/xorg/modules/drivers/scfb_drv.so
sh /tmp/otherbsd-recipe/display.sh /mnt/disk "$edition"
if [ "$edition" = redbsd ]; then
    sh -x /tmp/otherbsd-recipe/red-background.sh /mnt/disk
fi
sync
umount /mnt/disk
