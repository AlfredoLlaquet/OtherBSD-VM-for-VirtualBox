# Set the wallpaper that xfdesktop uses before a user makes a personal choice.
set -eu
root=${1%/}
image=/usr/local/share/backgrounds/redbsd/background1.png
test -s "$root$image"
binary="$root/usr/local/bin/xfdesktop"
test -x "$binary"
default=$(strings "$binary" | awk '/^\/usr\/local\/share\/backgrounds\/[^%]*\.(jpg|jpeg|png|svg)$/ { print; exit }')
if [ -z "$default" ]; then
    # Some builds compose the path at runtime. Use their installed default link.
    for file in "$root"/usr/local/share/backgrounds/xfce/xfce-default*; do
        [ -f "$file" ] || continue
        default=${file#"$root"}
        break
    done
fi
test -n "$default"
test -f "$root$default"
original=${default%.*}-original.${default##*.}
if [ ! -e "$root$original" ]; then cp -pL "$root$default" "$root$original"; fi
# Use a relative target so the file also resolves in a mounted offline disk.
case "$default" in
    /usr/local/share/backgrounds/xfce/*) link=../redbsd/background1.png ;;
    /usr/local/share/backgrounds/*)
        test "${default%/*}" = /usr/local/share/backgrounds
        link=redbsd/background1.png ;;
    *) exit 1 ;;
esac
ln -sfn "$link" "$root$default"
test -s "$root$default"
rm -f "$root/home/desktop/.config/autostart/redbsd-background.desktop" "$root/home/desktop/.local/bin/redbsd-background"
printf 'Installed RedBSD wallpaper as %s. The original remains at %s.\n' "$default" "$original"
