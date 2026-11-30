"""Operate on a separate, serial-numbered SATA target from a native DragonFly helper."""
import os
import subprocess
import time

from verify import vbox

NAME = "DragonFly-installer"


def install(work, helper, source, recipe, target):
    os.environ["VBOX_USER_HOME"] = str(work / "vbox-profile")
    vbox("createvm", "--name", NAME, "--ostype", "FreeBSD_64", "--basefolder", work, "--register")
    serial = work / "install.log"
    try:
        vbox("modifyvm", NAME, "--cpus", 2, "--memory", 4096, "--ioapic", "on", "--firmware", "bios",
             "--graphicscontroller", "vmsvga", "--vram", 64, "--nic1", "nat", "--nictype1", "82540EM",
             "--uart1", "0x3f8", 4, "--uartmode1", "file", serial, "--boot1", "disk", "--boot2", "none")
        vbox("storagectl", NAME, "--name", "SATA", "--add", "sata", "--controller", "IntelAhci")
        if source is not None:
            vbox("createmedium", "disk", "--filename", target, "--size", 40960, "--variant", "Standard")
        elif not target.is_file():
            raise FileNotFoundError(target)
        vbox("storageattach", NAME, "--storagectl", "SATA", "--port", 0, "--device", 0,
             "--type", "hdd", "--medium", target)
        vbox("setextradata", NAME, "VBoxInternal/Devices/ahci/0/Config/Port0/SerialNumber", "OtherBSDTarget")
        vbox("storagectl", NAME, "--name", "IDE", "--add", "ide", "--controller", "PIIX4")
        vbox("storageattach", NAME, "--storagectl", "IDE", "--port", 0, "--device", 0,
             "--type", "hdd", "--medium", helper)
        # Its HAMMER2 root and fstab reference the serial assigned by the upstream build.
        vbox("setextradata", NAME, "VBoxInternal/Devices/piix3ide/0/Config/PrimaryMaster/SerialNumber", "QM00001")
        media = (recipe,) if source is None else (source, recipe)
        for slot, dvd in enumerate(media):
            vbox("storageattach", NAME, "--storagectl", "IDE", "--port", 1, "--device", slot,
                 "--type", "dvddrive", "--medium", dvd)
        # Boot the IDE helper even though the SATA target is also present.
        vbox("setextradata", NAME, "VBoxInternal/Devices/pcbios/0/Config/HardDiskDevice", "piix3ide")
        vbox("startvm", NAME, "--type", "headless")
        deadline = time.monotonic() + 4800
        next_capture = time.monotonic() + 15
        recipe_started = False
        started = time.monotonic()
        with serial.open("rb") as stream:
            while 'VMState="running"' in vbox("showvminfo", NAME, "--machinereadable"):
                print(stream.read().decode(errors="replace"), end="", flush=True)
                if not recipe_started and time.monotonic() > next_capture:
                    picture = work / "console.png"
                    vbox("controlvm", NAME, "screenshotpng", picture)
                    try:
                        ocr = subprocess.run(["tesseract", str(picture), "stdout", "--psm", "6"],
                                             capture_output=True, text=True, timeout=20,
                                             env={**os.environ, "OMP_THREAD_LIMIT": "1"})
                    except subprocess.TimeoutExpired:
                        if time.monotonic() > deadline:
                            raise TimeoutError("DragonFly boot did not complete")
                        next_capture = time.monotonic() + 10
                        continue
                    print("Guest screen:", ocr.stdout.strip()[-1800:], flush=True)
                    words = ocr.stdout.lower()
                    if ("mountroot>" in words or "root mount failed" in words):
                        raise RuntimeError("DragonFly helper could not mount its own root disk")
                    if ("login:" in words or "login :" in words):
                        def line(command):
                            vbox("controlvm", NAME, "keyboardputstring", command)
                            vbox("controlvm", NAME, "keyboardputscancode", "1c", "9c")
                            time.sleep(1)
                        line("root")
                        line("")
                        line("sh")
                        line("mkdir -p /tmp/otherbsd")
                        line(f"mount -t cd9660 /dev/cd{len(media) - 1} /tmp/otherbsd")
                        line("sh /tmp/otherbsd/start.sh")
                        recipe_started = True
                    if "booting in" in words:
                        vbox("controlvm", NAME, "keyboardputscancode", "1c", "9c")
                    if not recipe_started and time.monotonic() - started > 300:
                        raise RuntimeError("The disposable DragonFly helper's login did not appear")
                    next_capture = time.monotonic() + 12
                if time.monotonic() > deadline:
                    raise TimeoutError("DragonFly installation exceeded the build time limit")
                time.sleep(4)
        data = serial.read_bytes().replace(b"\r", b"")
        print(data[-1600:].decode(errors="replace"), flush=True)
        if b"OTHERBSD_STAGE=0" not in data.splitlines():
            raise RuntimeError("DragonFly installer did not complete")
    finally:
        vbox("controlvm", NAME, "poweroff", quiet=True)
        vbox("unregistervm", NAME, quiet=True)
        vbox("closemedium", "disk", target, quiet=True)
        vbox("closemedium", "disk", helper, quiet=True)
