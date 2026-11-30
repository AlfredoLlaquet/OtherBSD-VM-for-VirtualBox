"""Install one amd64 BSD onto a new disk. All block devices are inside QEMU."""
import argparse
import hashlib
from pathlib import Path
import shutil
import socket
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
MIDNIGHT_PATH = "releases/amd64/ISO-IMAGES/4.0.9/MidnightBSD-4.0.9--amd64-disc1.iso"
MEDIA = {
    "midnightbsd": ("7e0bee661443a0559a02b3c654f5475296616a059d34571e8715cc8fa2c6677b", [
        "https://discovery.midnightbsd.org/ftp/" + MIDNIGHT_PATH,
        "https://midnightbsd.org/ftp/MidnightBSD/" + MIDNIGHT_PATH]),
    "nextbsd": ("fe3d5268b05594556d7452d7f5c0e7d509b16dbe13e372a4f92659ec9af3034a", [
        "https://github.com/nextbsd/nextbsd/releases/download/continuous-desktop/NextBSD-Desktop-amd64-27.0.0-208.iso"]),
    "gershwin": ("51cfb0bc691e19e50eac039f85615e26ad23073f2b877c5c49db01426b8e4e01", [
        "https://github.com/gershwin-desktop/gershwin-desktop/releases/download/nextbsd-rc/gershwin-on-nextbsd-rc-20261020060953-x86_64.iso"]),
    "dragonfly": ("373150a21eeb7ce0f20c7faf1b8129145bf3bf0463a45d0dc18aad274f7ed661", [
        "https://mirror-master.dragonflybsd.org/iso-images/dfly-x86_64-6.4.2_REL.iso.bz2"]),
    "redbsd": ("60de471197167da52de179bc7597e280b1e9b690c21b974c745f08fffe279805", [
        "https://www.redbsd.org/Download/Download/3"]),
}
HELPER = ("e4ca4db889f8559c9b9dfcacc70405c038476f4b6d41649b152d3809a2ed9e1f", [
    "https://download.freebsd.org/releases/VM-IMAGES/15.1-RELEASE/amd64/Latest/FreeBSD-15.1-RELEASE-amd64-BASIC-CLOUDINIT-ufs.qcow2.xz"])


def run(*args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def download(source, dest):
    digest, urls = source
    for url in urls:
        print("Fetching", url, flush=True)
        try:
            run("curl", "-fLsS", "--retry", "3", "--connect-timeout", "20",
                "--speed-limit", "4096", "--speed-time", "90", "--proto", "=https",
                "--proto-redir", "=https", "-o", dest, url)
            with dest.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual == digest:
                print("SHA256", actual, dest.name, flush=True)
                return
            print("Unexpected SHA256", actual, flush=True)
        except subprocess.CalledProcessError as error:
            print(error, flush=True)
    raise RuntimeError("Could not obtain verified " + dest.name)


def decompress(program, source, dest):
    with dest.open("xb") as output:
        run(program, "-dc", source, stdout=output)
    source.unlink()


def prepare_seed(work, edition):
    seed = work / "recipe"
    shutil.copytree(ROOT / "guest", seed)
    (seed / "meta-data").write_text(f"instance-id: otherbsd-{edition}\nlocal-hostname: diskbuilder\n")
    bootstrap = ["#!/bin/sh", "exec >/dev/ttyu0 2>&1", "mkdir -p /tmp/otherbsd-recipe"]
    for path in sorted(seed.glob("*.sh")):
        bootstrap.extend([f"cat > /tmp/otherbsd-recipe/{path.name} <<'OTHERBSD_FILE'",
                          path.read_text().rstrip(), "OTHERBSD_FILE"])
    bootstrap.extend([f"edition={edition} /bin/sh -x /tmp/otherbsd-recipe/install.sh",
                      "s=$?", "echo OTHERBSD_STAGE=$s", "sync", "/sbin/shutdown -p now"])
    (seed / "user-data").write_text("\n".join(bootstrap) + "\n")
    (seed / "start.sh").write_text(
        "#!/bin/sh\nfor port in /dev/ttyd0 /dev/ttyu0 /dev/cuaa0; do\n"
        "  if [ -c \"$port\" ]; then exec >\"$port\" 2>&1; break; fi\ndone\n"
        "/bin/sh -x /tmp/otherbsd/dragonfly.sh\ns=$?\necho OTHERBSD_STAGE=$s\nsync\n/sbin/shutdown -p now\n")
    out = work / "seed.iso"
    run("genisoimage", "-quiet", "-V", "CIDATA", "-J", "-r", "-o", out, seed)
    return out


def keyboard(monitor, command):
    with socket.socket(socket.AF_UNIX) as channel:
        channel.connect(str(monitor))
        channel.sendall((command + "\n").encode())
        channel.shutdown(socket.SHUT_WR)
        while channel.recv(8192):
            pass


def dragonfly_console(work, monitor):
    image = work / "console.ppm"
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        time.sleep(5)
        keyboard(monitor, "screendump " + str(image))
        if not image.exists():
            continue
        result = subprocess.run(["tesseract", str(image), "stdout"], capture_output=True, text=True)
        if any(word in result.stdout.lower() for word in ("login:", "to start the installer")):
            break
    else:
        raise TimeoutError("DragonFly live login did not appear")
    keys = {" ": "spc", "/": "slash", "-": "minus", ";": "semicolon", ".": "dot"}
    def line(value):
        for character in value:
            keyboard(monitor, "sendkey " + keys.get(character, character) + " 20")
            time.sleep(0.055)
        keyboard(monitor, "sendkey ret")
        time.sleep(1)
    line("root")
    line("sh")
    line("mkdir -p /tmp/otherbsd")
    line("mount_cd9660 /dev/cd1 /tmp/otherbsd")
    line("sh /tmp/otherbsd/start.sh")


def boot(work, stage, disk, *, helper=None, media=None, seed=None, dragonfly=False, firmware="bios"):
    args = ["qemu-system-x86_64", "-machine", "pc,accel=kvm:tcg", "-cpu", "max", "-smp", "2",
            "-m", "6144", "-vga", "std", "-display", "none", "-no-reboot",
            "-nic", "user,model=e1000", "-device", "ich9-ahci,id=sata",
            "-monitor", "unix:" + str(work / "monitor") + ",server=on,wait=off"]
    if firmware == "efi":
        args += ["-bios", "/usr/share/OVMF/OVMF_CODE_4M.fd"]
    def drive(name, path, fmt, port, is_cd=False, first=False, serial=None):
        options = f"if=none,id={name},file={path},format={fmt}"
        if is_cd:
            options += ",media=cdrom,readonly=on"
        device = ("ide-cd" if is_cd else "ide-hd") + f",bus=sata.{port},drive={name}"
        if first:
            device += ",bootindex=1"
        if serial:
            device += ",serial=" + serial
        args.extend(["-drive", options, "-device", device])
    if helper:
        drive("helper", helper, "qcow2", 0, first=True)
    drive("target", disk, "qcow2", 1 if helper else 0, first=not helper and not dragonfly, serial="OtherBSDTarget")
    if media:
        drive("dvd", media, "raw", 2, is_cd=True, first=dragonfly)
    if seed:
        drive("recipe", seed, "raw", 3, is_cd=True)
    log = work / (stage + ".log")
    (work / "monitor").unlink(missing_ok=True)
    with log.open("wb") as output, subprocess.Popen(args + ["-serial", "stdio"], stdin=subprocess.DEVNULL,
                                                   stdout=output, stderr=subprocess.STDOUT) as machine:
        try:
            if dragonfly:
                dragonfly_console(work, work / "monitor")
            deadline = time.monotonic() + 5400
            with log.open("rb") as stream:
                while machine.poll() is None:
                    print(stream.read().decode(errors="replace"), end="", flush=True)
                    if time.monotonic() > deadline:
                        raise TimeoutError(f"{stage} timed out")
                    time.sleep(4)
        finally:
            if machine.poll() is None:
                machine.kill()
                machine.wait()
    lines = log.read_bytes().replace(b"\r", b"").splitlines()
    print(b"\n".join(lines[-16:]).decode(errors="replace"), flush=True)
    if machine.returncode or b"OTHERBSD_STAGE=0" not in lines:
        raise RuntimeError("Guest failed at stage " + stage)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("edition", choices=MEDIA)
    cli.add_argument("work", type=Path, help="a new build directory with at least 40 GiB free")
    args = cli.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    edition = args.edition
    media = work / "source.iso"
    source = work / "source.bz2" if edition == "dragonfly" else media
    download(MEDIA[edition], source)
    if source != media:
        decompress("bzip2", source, media)
    seed = prepare_seed(work, edition)
    disk = work / "target.qcow2"
    run("qemu-img", "create", "-q", "-f", "qcow2", disk, "40G")
    if edition == "dragonfly":
        boot(work, "install", disk, media=media, seed=seed, dragonfly=True)
    else:
        compressed = work / "helper.xz"
        helper = work / "helper.qcow2"
        download(HELPER, compressed)
        decompress("xz", compressed, helper)
        boot(work, "install", disk, helper=helper, media=media, seed=seed)
        helper.unlink()
        if edition in ("midnightbsd", "redbsd"):
            boot(work, "packages", disk)
    media.unlink()
    run("qemu-img", "check", "-q", disk)
    result = work / (edition + "-amd64.vdi")
    run("qemu-img", "convert", "-O", "vdi", disk, result)
    run("qemu-img", "compare", "-f", "qcow2", "-F", "vdi", disk, result)
    disk.unlink()


if __name__ == "__main__":
    main()
