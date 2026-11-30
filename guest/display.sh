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

if [ "$edition" = dragonfly ]; then
    # Xorg's UNIX sockets are temporary. Start each boot with a clean /tmp.
    test -d "$root/tmp" && test ! -L "$root/tmp"
    chmod 1777 "$root/tmp"
    if ! awk '$2 == "/tmp" { found=1 } END { exit !found }' "$root/etc/fstab"; then
        printf 'tmpfs /tmp tmpfs rw,nosuid,noexec,nodev 0 0\n' >> "$root/etc/fstab"
    fi
    # The fixed virtual keyboard and pointer can use DragonFly's console drivers.
    cat > "$directory/30-virtualbox-input.conf" <<'XORG'
Section "ServerFlags"
    Option "AutoAddDevices" "false"
EndSection
Section "InputDevice"
    Identifier "VirtualBox keyboard"
    Driver "kbd"
    Option "XkbRules" "base"
    Option "XkbLayout" "us"
EndSection
Section "InputDevice"
    Identifier "VirtualBox pointer"
    Driver "mouse"
    Option "Device" "/dev/sysmouse"
    Option "Protocol" "SysMouse"
EndSection
Section "ServerLayout"
    Identifier "VirtualBox desktop"
    Screen "VirtualBox screen"
    InputDevice "VirtualBox keyboard" "CoreKeyboard"
    InputDevice "VirtualBox pointer" "CorePointer"
EndSection
XORG
    grep -qx 'moused_enable="YES"' "$root/etc/rc.conf" || printf 'moused_enable="YES"\n' >> "$root/etc/rc.conf"
fi
