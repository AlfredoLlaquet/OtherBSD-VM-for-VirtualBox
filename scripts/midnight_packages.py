"""Assemble native MidnightBSD desktop packages on an auxiliary installation DVD."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import time

INDEX_URL = "https://index.mport.midnightbsd.org/amd64/4.0/index.db.zst"
MIRRORS = ("https://discovery.midnightbsd.org/ftp/mports/packages/amd64/4.0/",
           "https://www.midnightbsd.org/ftp/MidnightBSD/mports/packages/amd64/4.0/")


def fetch(urls, dest, expected):
    for url in urls:
        result = subprocess.run(["curl", "-fsSL", "--retry", "2", "--connect-timeout", "12",
                                 "--max-time", "240", "--proto", "=https", "--proto-redir", "=https",
                                 url, "-o", str(dest)])
        if result.returncode == 0:
            with dest.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == expected:
                    return
    raise RuntimeError("Could not fetch the verified package " + dest.name)


def prepare(work):
    directory = work / "mport"
    directory.mkdir()
    packed = work / "index.db.zst"
    digest = subprocess.check_output(["curl", "-fsSL", "--retry", "3", "--max-time", "30",
                                      INDEX_URL + ".sha256"], text=True).split()
    expected = next(value.lower() for value in digest if len(value) == 64 and
                    all(c in "0123456789abcdefABCDEF" for c in value))
    fetch([INDEX_URL], packed, expected)
    index = directory / "index.db"
    with index.open("wb") as output:
        subprocess.run(["zstd", "-dc", packed], check=True, stdout=output)
    print("Native mport index SHA256:", expected, flush=True)
    # Walk the selected packages' dependency edges in the upstream catalog.
    with sqlite3.connect(index) as db:
        rows = db.execute("""
            WITH RECURSIVE wanted(name) AS (
                VALUES ('midnightbsd-desktop'), ('mlogind'), ('xterm')
                UNION SELECT d.d_pkg FROM depends d JOIN wanted w ON d.pkg = w.name
            )
            SELECT DISTINCT p.bundlefile, p.hash FROM wanted w JOIN packages p ON p.pkg = w.name
            ORDER BY p.bundlefile
        """).fetchall()
    if not rows:
        raise RuntimeError("The mport index did not contain the desktop packages")

    def one(row):
        name, sha = row
        if Path(name).name != name or not name.endswith(".mport"):
            raise ValueError("Invalid package name in index")
        fetch([base + name for base in MIRRORS], directory / name, sha)

    print("Downloading", len(rows), "native desktop package bundles", flush=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        for count, _ in enumerate(pool.map(one, rows), 1):
            if count % 25 == 0:
                print("Checked", count, "of", len(rows), flush=True)
    dvd = work / "packages.iso"
    subprocess.run(["genisoimage", "-quiet", "-iso-level", "3", "-V", "MPORT", "-J", "-r",
                    "-o", str(dvd), str(directory)], check=True)
    return dvd


def install(work, disk, dvd):
    """Let the native kernel provision its first boot on the final VM hardware."""
    from verify import vbox

    name = "MidnightBSD-provision"
    native = work / "midnight-provision.vdi"
    log = work / "packages.log"
    os.environ["VBOX_USER_HOME"] = str(work / "vbox-profile")
    subprocess.run(["qemu-img", "convert", "-f", "qcow2", "-O", "vdi", disk, native], check=True)
    subprocess.run(["qemu-img", "compare", "-f", "qcow2", "-F", "vdi", disk, native], check=True)
    vbox("createvm", "--name", name, "--ostype", "FreeBSD_64", "--basefolder", work, "--register")
    try:
        vbox("modifyvm", name, "--firmware", "efi64", "--cpus", 1, "--memory", 4096,
             "--ioapic", "on", "--graphicscontroller", "vmsvga", "--vram", 128,
             "--usb-ohci", "on", "--mouse", "usbtablet", "--nic1", "nat", "--nictype1", "82540EM",
             "--uart1", "0x3f8", 4, "--uartmode1", "file", log, "--boot1", "disk", "--boot2", "none")
        vbox("storagectl", name, "--name", "SATA", "--add", "sata", "--controller", "IntelAhci")
        for port, kind, path in ((0, "hdd", native), (1, "dvddrive", dvd)):
            vbox("storageattach", name, "--storagectl", "SATA", "--port", port, "--device", 0,
                 "--type", kind, "--medium", path)
        vbox("startvm", name, "--type", "headless")
        deadline = time.monotonic() + 3600
        completed = False
        clean_shutdown = None
        tail = b""
        with log.open("rb") as output:
            while 'VMState="running"' in vbox("showvminfo", name, "--machinereadable"):
                chunk = output.read()
                print(chunk.decode(errors="replace"), end="", flush=True)
                tail = (tail + chunk)[-65536:]
                if not completed and b"OTHERBSD_STAGE=0" in tail.splitlines():
                    completed = True
                    tail = tail.split(b"OTHERBSD_STAGE=0", 1)[1]
                if completed and clean_shutdown is None and b"All buffers synced." in tail:
                    clean_shutdown = time.monotonic()
                if clean_shutdown is not None and time.monotonic() - clean_shutdown >= 45:
                    print("MidnightBSD finished disk synchronization. Powering off the halted VM.", flush=True)
                    vbox("controlvm", name, "poweroff", quiet=True)
                    break
                if time.monotonic() > deadline:
                    vbox("controlvm", name, "screenshotpng", work / "console.png")
                    raise TimeoutError("MidnightBSD package installation exceeded an hour")
                time.sleep(4)
        if b"OTHERBSD_STAGE=0" not in log.read_bytes().replace(b"\r", b"").splitlines():
            raise RuntimeError("MidnightBSD did not complete native desktop provisioning")
    finally:
        vbox("controlvm", name, "poweroff", quiet=True)
        vbox("unregistervm", name, quiet=True)
        vbox("closemedium", "disk", native, quiet=True)
    updated = work / "midnight-installed.qcow2"
    subprocess.run(["qemu-img", "convert", "-f", "vdi", "-O", "qcow2", native, updated], check=True)
    subprocess.run(["qemu-img", "compare", "-f", "vdi", "-F", "qcow2", native, updated], check=True)
    updated.replace(disk)
    native.unlink()
