# This script runs in the to-be-installed root, with its own package manager.
set -eu
export PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
edition=$1
case "$edition" in
midnightbsd)
    export ASSUME_ALWAYS_YES=yes
    mkdir -p /packages /var/db/mport
    mount_cd9660 /dev/cd0 /packages
    install -m 644 /packages/index.db /var/db/mport/index.db
    # The upstream trust bundle uses a symlink as a sample file. mport expects
    # the sample destination to exist when its source is a symbolic link.
    mkdir -p /usr/local/share/certs /usr/local/etc/ssl
    tar -xOf /packages/ca_root_nss-*.mport share/certs/ca-root-nss.crt > /usr/local/share/certs/ca-root-nss.crt
    test -s /usr/local/share/certs/ca-root-nss.crt
    if [ ! -e /usr/local/etc/ssl/cert.pem ]; then
        ln -sf ../../share/certs/ca-root-nss.crt /usr/local/etc/ssl/cert.pem
    fi
    for package in midnightbsd-desktop mlogind xterm; do
        mport install "$package"
    done
    umount /packages
    rmdir /packages
    ;;
redbsd)
    export ASSUME_ALWAYS_YES=yes
    pkg bootstrap -fy
    pkg install -y xorg xfce xfce4-terminal xterm sddm xf86-video-scfb
    ;;
dragonfly)
    export ASSUME_ALWAYS_YES=yes
    pkg update -f
    pkg upgrade -y
    pkg install -y xorg xfce xfce4-terminal xterm slim
    ;;
esac
test -x /usr/local/bin/startxfce4
test -x /usr/local/bin/xterm
test -x /usr/local/bin/xfce4-panel
pw useradd desktop -c Desktop -m -s /bin/sh -G wheel,operator
if pw groupshow video >/dev/null 2>&1; then pw groupmod video -m desktop; fi
printf '%s\n' OpenSesame | pw usermod desktop -h 0
printf '%s\n' CheckOut_TheCrumbs.org | pw usermod root -h 0
cat >> /etc/rc.conf <<SETTINGS
hostname="$edition"
ifconfig_em0="DHCP"
dbus_enable="YES"
sshd_enable="NO"
SETTINGS
printf 'proc /proc procfs rw 0 0\n' >> /etc/fstab
mkdir -p /proc
printf '#!/bin/sh\nexec /usr/local/bin/startxfce4\n' > /home/desktop/.xinitrc
cp /home/desktop/.xinitrc /home/desktop/.xsession
chown desktop /home/desktop/.xinitrc /home/desktop/.xsession
chmod 755 /home/desktop/.xinitrc /home/desktop/.xsession
case "$edition" in
midnightbsd)
    printf 'mlogind_enable="YES"\n' >> /etc/rc.conf
    conf=/usr/local/etc/mlogind.conf
    [ -f "$conf" ] || cp "$conf.sample" "$conf"
    sed -i '' -e '/^[[:space:]]*default_user[[:space:]]/d' -e '/^[[:space:]]*auto_login[[:space:]]/d' "$conf"
    printf '\ndefault_user desktop\nauto_login yes\n' >> "$conf"
    ;;
redbsd)
    mkdir -p /usr/local/etc/X11/xorg.conf.d
    cat > /usr/local/etc/X11/xorg.conf.d/20-virtualbox-framebuffer.conf <<'XORG'
Section "Device"
    Identifier "VirtualBox EFI framebuffer"
    Driver "scfb"
EndSection
XORG
    home=/home/desktop
    mkdir -p "$home/.config/autostart" "$home/.local/bin"
    cat > "$home/.local/bin/redbsd-background" <<'WALL'
#!/bin/sh
background=/usr/local/share/backgrounds/redbsd/background1.png
for attempt in 1 2 3 4 5 6 7 8 9 10; do
    keys=$(xfconf-query -c xfce4-desktop -l | grep '/last-image$')
    if [ -n "$keys" ]; then
        for key in $keys; do xfconf-query -c xfce4-desktop -p "$key" -s "$background" || exit 1; done
        rm -f "$HOME/.config/autostart/redbsd-background.desktop"
        exit 0
    fi
    sleep 2
done
WALL
    chmod 755 "$home/.local/bin/redbsd-background"
    printf '[Desktop Entry]\nType=Application\nName=RedBSD background\nExec=/home/desktop/.local/bin/redbsd-background\n' > "$home/.config/autostart/redbsd-background.desktop"
    chown -R desktop "$home/.config" "$home/.local"
    printf 'sddm_enable="YES"\n' >> /etc/rc.conf
    mkdir -p /usr/local/etc/sddm.conf.d
    printf '[Autologin]\nUser=desktop\nSession=xfce.desktop\n' > /usr/local/etc/sddm.conf.d/80-desktop.conf
    ;;
dragonfly)
    printf 'slim_enable="YES"\n' >> /etc/rc.conf
    conf=/usr/local/etc/slim.conf
    [ -f "$conf" ] || cp "$conf.sample" "$conf"
    sed -i '' -e '/^[[:space:]]*default_user[[:space:]]/d' -e '/^[[:space:]]*auto_login[[:space:]]/d' "$conf"
    printf '\ndefault_user desktop\nauto_login yes\n' >> "$conf"
    ;;
esac
rm -f /etc/ssh/ssh_host_* /var/db/dbus/machine-id /var/db/dhclient.leases.*
if command -v pkg >/dev/null 2>&1 && [ "$edition" != midnightbsd ]; then pkg clean -ay; fi
