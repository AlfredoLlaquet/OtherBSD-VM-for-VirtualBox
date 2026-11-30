"""Run the native DragonFly installer against a disposable, serial-numbered disk."""
import os
import subprocess
import time

from verify import vbox

NAME = "DragonFly-installer"


def install(work, installer, source, target):
    os.environ["VBOX_USER_HOME"] = str(work / "vbox-profile")
    vbox("createvm", "--name", NAME, "--ostype", "FreeBSD_64", "--basefolder", work, "--register")
    serial = work / "install.log"
    try:
        vbox("modifyvm", NAME, "--cpus", 2, "--memory", 4096, "--ioapic", "on", "--firmware", "bios",
             "--graphicscontroller", "vmsvga", "--vram", 64, "--nic1", "nat", "--nictype1", "82540EM",
             "--uart1", "0x3f8", 4, "--uartmode1", "file", serial, "--boot1", "dvd", "--boot2", "disk")
        vbox("storagectl", NAME, "--name", "SATA", "--add", "sata", "--controller", "IntelAhci")
        vbox("createmedium", "disk", "--filename", target, "--size", 40960, "--variant", "Standard")
        vbox("storageattach", NAME, "--storagectl", "SATA", "--port", 0, "--device", 0,
             "--type", "hdd", "--medium", target)
        vbox("setextradata", NAME, "VBoxInternal/Devices/ahci/0/Config/Port0/SerialNumber", "OtherBSDTarget")
        vbox("storagectl", NAME, "--name", "IDE", "--add", "ide", "--controller", "PIIX4")
        for port, dvd in enumerate((installer, source)):
            vbox("storageattach", NAME, "--storagectl", "IDE", "--port", port, "--device", 0,
                 "--type", "dvddrive", "--medium", dvd)
        vbox("startvm", NAME, "--type", "headless")
        deadline = time.monotonic() + 4800
        next_capture = time.monotonic() + 45
        with serial.open("rb") as stream:
            while 'VMState="running"' in vbox("showvminfo", NAME, "--machinereadable"):
                print(stream.read().decode(errors="replace"), end="", flush=True)
                if time.monotonic() > next_capture:
                    picture = work / "console.png"
                    vbox("controlvm", NAME, "screenshotpng", picture)
                    ocr = subprocess.run(["tesseract", str(picture), "stdout", "--psm", "6"],
                                         capture_output=True, text=True, timeout=15)
                    print("Guest screen:", ocr.stdout.strip()[-1800:], flush=True)
                    next_capture = time.monotonic() + 75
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
