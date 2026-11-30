# Copy RedBSD's own loader branding and desktop wallpaper into the installed system.
set -eu
root=$1
disc=$2
cp -p "$disc"/boot/images/*redbsd* "$root/boot/images/"
cp "$disc/boot/images/freebsd-brand-rev.png" "$disc/boot/images/freebsd-logo-rev.png" "$root/boot/images/"
cp "$disc/boot/loader.conf.d/redbsd-splash.conf" "$root/boot/loader.conf.d/"
# The upstream fragment names gfx-redbsd. Register its PNG with the installed Lua loader.
sed 's|/boot/images/freebsd-logo-rev.png|/boot/images/redbsd-logo-rev.png|' \
    "$root/boot/lua/gfx-orb.lua" > "$root/boot/lua/gfx-redbsd.lua"
mkdir -p "$root/usr/local/share/backgrounds/redbsd"
theme=/tmp/otherbsd-red-theme.tar.gz
fetch -qo "$theme" https://www.redbsd.org/Download/Download/4
test "$(sha256 -q "$theme")" = 9682ba27c5436b5fb5d29962558525065a4435bd268a40fd7f287580e967799b
tar -xOf "$theme" redbsd-metapackage-1.20260715/06_theme/background1.png > "$root/usr/local/share/backgrounds/redbsd/background1.png"
test -s "$root/usr/local/share/backgrounds/redbsd/background1.png"
