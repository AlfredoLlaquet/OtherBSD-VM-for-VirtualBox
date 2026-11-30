# Inspect the already exercised disposable disk after a failed desktop check.
set -eu
. /tmp/otherbsd/dragonfly-target.sh
root=/tmp/target
mkdir -p "$root"
mount_hammer2 -o ro "/dev/${disk}s1d@ROOT" "$root"
for file in "$root"/var/log/Xorg*.log "$root"/var/log/slim.log "$root"/var/log/messages "$root"/home/desktop/.xsession-errors; do
    [ -f "$file" ] || continue
    printf '\n--- %s ---\n' "$file"
    tail -220 "$file"
done
umount "$root"
