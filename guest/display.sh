# Configure the fixed VirtualBox video adapter in a mounted guest.
set -eu
root=$1
edition=$2
case "$edition" in
    redbsd|midnightbsd) driver=scfb ;;
    dragonfly) driver=vesa ;;
    *) exit 1 ;;
esac
directory="$root/usr/local/etc/X11/xorg.conf.d"
mkdir -p "$directory"
cat > "$directory/20-virtualbox-framebuffer.conf" <<XORG
Section "Device"
    Identifier "VirtualBox video"
    Driver "$driver"
    BusID "PCI:0:2:0"
EndSection
Section "Screen"
    Identifier "VirtualBox screen"
    Device "VirtualBox video"
    DefaultDepth 24
EndSection
XORG
if [ "$edition" = redbsd ]; then
    test -s "$root/boot/images/redbsd-logo-rev.png"
    sed 's|/boot/images/freebsd-logo-rev.png|/boot/images/redbsd-logo-rev.png|' \
        "$root/boot/lua/gfx-orb.lua" > "$root/boot/lua/gfx-redbsd.lua"
fi
