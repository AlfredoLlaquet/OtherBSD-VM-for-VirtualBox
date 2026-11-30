# Identify the SATA target, distinct from the IDE helper. Source this in the guest.
disk=
for node in /dev/da[0-9]; do
    [ -c "$node" ] || continue
    if camcontrol inquiry "${node#/dev/}" -S 2>/dev/null | grep -Fq OtherBSDTarget; then
        disk=${node#/dev/}
        break
    fi
done
if [ -z "$disk" ] && [ -L /dev/serno/OtherBSDTarget ]; then
    disk=$(basename "$(readlink /dev/serno/OtherBSDTarget)")
fi
case "$disk" in da[0-9]) ;; *) camcontrol devlist; ls -l /dev/serno; exit 1 ;; esac
