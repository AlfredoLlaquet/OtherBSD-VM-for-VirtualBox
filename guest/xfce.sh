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
    # mport can preserve a sample's destination even when the sample is a symlink.
    # Seed only the configuration file, then let mport own its bundle and sample.
    mkdir -p /usr/local/etc/ssl
    cert=/usr/local/etc/ssl/cert.pem
    tar -xOf /packages/ca_root_nss-*.mport share/certs/ca-root-nss.crt > "$cert"
    test -s "$cert"
    # Printing every installed path over a hardware-speed UART can take longer
    # than the package transaction. Keep the detail locally and report progress.
    install_mport() {
        log=/var/tmp/otherbsd-mport.log
        printf 'Installing MidnightBSD package %s\n' "$1"
        mport install "$1" > "$log" 2>&1 &
        pid=$!
        (
            while kill -0 "$pid" 2>/dev/null; do
                sleep 30
                tail -n 1 "$log"
            done
        ) &
        progress=$!
        status=0
        wait "$pid" || status=$?
        kill "$progress" 2>/dev/null || true
        wait "$progress" 2>/dev/null || true
        if [ "$status" -ne 0 ]; then tail -80 "$log"; return "$status"; fi
        rm -f "$log"
        printf 'Installed MidnightBSD package %s\n' "$1"
    }
    install_mport ca_root_nss
    cmp "$cert" /usr/local/share/certs/ca-root-nss.crt
    ln -sf ../../share/certs/ca-root-nss.crt "$cert"
    test -s "$cert"
    for package in midnightbsd-desktop mlogind xterm; do
        install_mport "$package"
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
    pkg install -y xorg xfce xfce4-terminal xterm slim xf86-input-libinput xf86-input-evdev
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
    /bin/sh /root/otherbsd-red-background.sh /
    rm /root/otherbsd-red-background.sh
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
