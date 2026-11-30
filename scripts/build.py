"""Install one amd64 BSD onto a new disk. All block devices are inside QEMU."""
import argparse
import hashlib
import json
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


def prepare_seed(work, edition, task="install"):
    seed = work / "recipe"
    shutil.copytree(ROOT / "guest", seed)
    (seed / "meta-data").write_text(f"instance-id: otherbsd-{edition}\nlocal-hostname: diskbuilder\n")
    bootstrap = ["#!/bin/sh", "exec >/dev/ttyu0 2>&1", "mkdir -p /tmp/otherbsd-recipe"]
    for path in sorted(seed.glob("*.sh")):
        bootstrap.extend([f"cat > /tmp/otherbsd-recipe/{path.name} <<'OTHERBSD_FILE'",
                          path.read_text().rstrip(), "OTHERBSD_FILE"])
    bootstrap.extend([f"edition={edition} /bin/sh -x /tmp/otherbsd-recipe/{task}.sh",
                      "s=$?", "echo OTHERBSD_STAGE=$s", "sync", "/sbin/shutdown -p now"])
    (seed / "user-data").write_text("\n".join(bootstrap) + "\n")
    if edition == "dragonfly":
        entry = {"install": "dragonfly.sh", "repair": "dragonfly-repair.sh", "inspect": "dragonfly-inspect.sh"}[task]
        (seed / "start.sh").write_text(
            "#!/bin/sh\n"
            "for port in /dev/cuaa0 /dev/ttyd0 /dev/ttyu0; do\n"
            "  if [ -c \"$port\" ]; then exec >\"$port\" 2>&1; break; fi\n"
            "done\n"
            f"sh -x /tmp/otherbsd/{entry}\nstatus=$?\n"
            "echo OTHERBSD_STAGE=$status\nsync\n/sbin/shutdown -p now\n")
    out = work / "seed.iso"
    run("genisoimage", "-quiet", "-V", "CIDATA", "-J", "-r", "-o", out, seed)
    return out


def show_console(work):
    image = work / "console.ppm"
    try:
        with socket.socket(socket.AF_UNIX) as channel:
            channel.settimeout(8)
            channel.connect(str(work / "monitor"))
            with channel.makefile("rwb", buffering=0) as session:
                session.readline()
                for command in ({"execute": "qmp_capabilities"},
                                {"execute": "screendump", "arguments": {"filename": str(image)}}):
                    session.write(json.dumps(command).encode() + b"\n")
                    while True:
                        response = json.loads(session.readline())
                        if "return" in response:
                            break
                        if "error" in response:
                            raise ValueError(response["error"])
        result = subprocess.run(["tesseract", str(image), "stdout", "--psm", "6"],
                                capture_output=True, text=True, timeout=15)
        print("Guest screen:", result.stdout.strip()[-1700:], flush=True)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print("Guest screen unavailable:", error, flush=True)


def boot(work, stage, disk, *, helper=None, media=None, seed=None, firmware="bios"):
    args = ["qemu-system-x86_64", "-machine", "pc,accel=kvm:tcg", "-cpu", "max", "-smp", "2",
            "-m", "6144", "-vga", "std", "-display", "none", "-no-reboot",
            "-nic", "user,model=e1000", "-device", "ich9-ahci,id=sata",
            "-qmp", "unix:" + str(work / "monitor") + ",server=on,wait=off"]
    if firmware == "efi":
        firmware_vars = work / (stage + "-efi-vars.fd")
        shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", firmware_vars)
        args += ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
                 "-drive", f"if=pflash,format=raw,file={firmware_vars}"]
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
    drive("target", disk, "qcow2", 1 if helper else 0, first=not helper, serial="OtherBSDTarget")
    if media:
        drive("dvd", media, "raw", 2, is_cd=True)
    if seed:
        drive("recipe", seed, "raw", 3, is_cd=True)
    log = work / (stage + ".log")
    (work / "monitor").unlink(missing_ok=True)
    with log.open("wb") as output, subprocess.Popen(args + ["-serial", "stdio"], stdin=subprocess.DEVNULL,
                                                   stdout=output, stderr=subprocess.STDOUT) as machine:
        try:
            screen_at = time.monotonic() + 60
            deadline = time.monotonic() + 5400
            with log.open("rb") as stream:
                while machine.poll() is None:
                    print(stream.read().decode(errors="replace"), end="", flush=True)
                    if time.monotonic() > screen_at:
                        show_console(work)
                        screen_at = time.monotonic() + 90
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


def dragonfly_helper(work):
    compressed = work / "dragonfly-helper.zst"
    download(("5ebd23d6c8d330d63ac8478ac28baee650a19d093e5adc40e57475acf9c9a7fa", [
        "https://github.com/vmactions/dragonflybsd-builder/releases/download/v0.9.8/dragonflybsd-6.4.2.qcow2.zst"
    ]), compressed)
    helper = work / "dragonfly-helper.qcow2"
    decompress("zstd", compressed, helper)
    boot_disk = work / "dragonfly-helper.vdi"
    run("qemu-img", "convert", "-O", "vdi", helper, boot_disk)
    helper.unlink()
    return boot_disk


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("edition", choices=MEDIA)
    cli.add_argument("work", type=Path, help="a new build directory with at least 40 GiB free")
    cli.add_argument("--repair", type=Path, help="a digest-checked existing Xfce VDI")
    args = cli.parse_args()
    if args.repair and args.edition not in ("redbsd", "midnightbsd", "dragonfly"):
        cli.error("A display repair applies to installed Xfce editions")
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    edition = args.edition
    media = work / "source.iso"
    source = work / "source.bz2" if edition == "dragonfly" else media
    if not args.repair:
        download(MEDIA[edition], source)
        if source != media:
            decompress("bzip2", source, media)
    disk = work / "target.qcow2"
    if edition == "dragonfly":
        from dragonfly_vbox import install

        boot_disk = dragonfly_helper(work)
        native_disk = work / "installed.vdi"
        if args.repair:
            shutil.copyfile(args.repair, native_disk)
        recipe = prepare_seed(work, edition, "repair" if args.repair else "install")
        install(work, boot_disk, None if args.repair else media, recipe, native_disk)
        boot_disk.unlink()
        run("qemu-img", "convert", "-f", "vdi", "-O", "qcow2", native_disk, disk)
        run("qemu-img", "compare", "-f", "vdi", "-F", "qcow2", native_disk, disk)
        native_disk.unlink()
    else:
        if args.repair:
            run("qemu-img", "convert", "-f", "vdi", "-O", "qcow2", args.repair, disk)
            run("qemu-img", "compare", "-f", "vdi", "-F", "qcow2", args.repair, disk)
        else:
            run("qemu-img", "create", "-q", "-f", "qcow2", disk, "40G")
        compressed = work / "helper.xz"
        helper = work / "helper.qcow2"
        download(HELPER, compressed)
        decompress("xz", compressed, helper)
        task = "repair" if args.repair else "install"
        boot(work, task, disk, helper=helper, media=None if args.repair else media,
             seed=prepare_seed(work, edition, task))
        helper.unlink()
        if edition == "midnightbsd" and not args.repair:
            from midnight_packages import prepare, install
            install(work, disk, prepare(work))
        elif edition == "redbsd" and not args.repair:
            boot(work, "packages", disk)
    media.unlink(missing_ok=True)
    run("qemu-img", "check", "-q", disk)
    result = work / (edition + "-amd64.vdi")
    run("qemu-img", "convert", "-O", "vdi", disk, result)
    run("qemu-img", "compare", "-f", "qcow2", "-F", "vdi", disk, result)
    disk.unlink()


if __name__ == "__main__":
    main()
