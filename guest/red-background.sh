# Seed the wallpaper that Xfce displays before a user chooses a personal image.
set -eu
root=${1%/}
base=/usr/local/share/backgrounds
image="$base/redbsd/background1.png"
default="$base/xfce/xfce-x.svg"
test -s "$root$image"
test -s "$root$default"
original="$base/xfce/xfce-x-original.svg"
if [ ! -e "$root$original" ]; then cp -pL "$root$default" "$root$original"; fi
ln -sfn ../redbsd/background1.png "$root$default"
test -s "$root$default"
# The EFI framebuffer and VMSVGA can expose different RandR outputs. Seed the
# desktop account's first workspace for either profile and Xfce's index fallback.
conf="$root/home/desktop/.config/xfce4/xfconf/xfce-perchannel-xml"
mkdir -p "$conf"
{
    printf '%s\n' '<?xml version="1.0" encoding="UTF-8"?>' '<channel name="xfce4-desktop" version="1.0">' '  <property name="backdrop" type="empty">' '    <property name="screen0" type="empty">'
    for monitor in default 0 VGA-1 Virtual-1 Virtual1; do
        printf '      <property name="monitor%s" type="empty"><property name="workspace0" type="empty">\n' "$monitor"
        printf '        <property name="last-image" type="string" value="%s"/>\n' "$image"
        printf '        <property name="image-style" type="int" value="5"/>\n'
        printf '      </property></property>\n'
    done
    printf '%s\n' '    </property>' '  </property>' '</channel>'
} > "$conf/xfce4-desktop.xml"
uid=$(awk -F: '$1 == "desktop" {print $3}' "$root/etc/passwd")
test -n "$uid"
chown -R "$uid" "$root/home/desktop/.config"
rm -f "$root/home/desktop/.config/autostart/redbsd-background.desktop" "$root/home/desktop/.local/bin/redbsd-background"
printf 'Installed RedBSD wallpaper in the desktop profile and preserved %s.\n' "$original"
