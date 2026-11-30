"""Exercise an installed VDI without attaching installer media."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from PIL import Image, ImageStat

CONFIG = {
    "nextbsd": ("efi64", 6144), "gershwin": ("efi64", 6144),
    "midnightbsd": ("efi64", 4096), "redbsd": ("efi64", 4096),
    "dragonfly": ("bios", 4096),
}
NAME = "OtherBSD-desktop"


def vbox(*args, quiet=False):
    result = subprocess.run(["VBoxManage", *map(str, args)], capture_output=True, text=True, timeout=90)
    if result.returncode and not quiet:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return result.stdout


def vm_state(name):
    # VirtualBox can briefly refuse a shared console lock while handing off power.
    for _ in range(20):
        info = vbox("showvminfo", name, "--machinereadable", quiet=True)
        state = re.search(r'^VMState="([^"]+)"$', info, re.MULTILINE)
        if state:
            return state.group(1)
        time.sleep(0.5)
    raise RuntimeError("VirtualBox could not report the power state of " + name)


def control(*args):
    return vbox("controlvm", NAME, *args)


def keys(*codes):
    control("keyboardputscancode", *codes)


def enter():
    keys("1c", "9c")


def write(text):
    control("keyboardputstring", text)
    enter()


def capture(path):
    for _ in range(10):
        try:
            control("screenshotpng", path)
            with Image.open(path) as image:
                colors = len(image.convert("RGB").resize((160, 120)).getcolors(20000))
            result = subprocess.run(["tesseract", str(path), "stdout", "--psm", "11"],
                                    text=True, capture_output=True, timeout=20,
                                    env={**os.environ, "OMP_THREAD_LIMIT": "1"})
            return colors, result.stdout.strip()
        except (OSError, RuntimeError, subprocess.TimeoutExpired):
            status = vm_state(NAME)
            if status != "running":
                raise RuntimeError("VirtualBox guest stopped: " + status)
            time.sleep(2)
    raise RuntimeError("VirtualBox framebuffer unavailable")


def check(edition, evidence, number):
    shot = evidence / f"boot-{number}.png"
    deadline = time.monotonic() + 360
    last = ""
    native = edition in ("nextbsd", "gershwin")
    attempts = 0
    tried_graphical_vt = False
    signed_in = False
    time.sleep(25)
    while time.monotonic() < deadline:
        colors, words = capture(shot)
        if last != words:
            print(f"Boot {number}, {colors} colors: {words[:650]}", flush=True)
            last = words
        if colors < 100 and native:
            time.sleep(8)
            continue
        if native:
            # Require the signed-in file manager and a second piece of its desktop.
            text = words.lower()
            if ("workspace" in text and re.search(r'\b(file|applications|home|services|computer|trash|view)\b', text)
                    and not re.search(r'passwor|log\s?in|sign\s?in', text)):
                if number == 1:
                    shutil.copyfile(shot, evidence / "desktop.png")
                return words
            if attempts < 4:
                if number == 1 and attempts == 0:
                    shutil.copyfile(shot, evidence / "greeter.png")
                if attempts % 2:
                    write("admin")
                enter()
                attempts += 1
                time.sleep(12)
        else:
            console = re.search(r'FreeBSD/|MidnightBSD/|DragonFly/|ttyv[0-9iI]|login\s*[:]|EFI Firmware|kernel|device [0-9]|timecounter', words, re.I)
            if console or colors < 450:
                if not tried_graphical_vt and "login" in words.lower() and time.monotonic() > deadline - 250:
                    # FreeBSD-family display managers conventionally run on ttyv8.
                    keys("1d", "38", "43", "c3", "b8", "9d")
                    tried_graphical_vt = True
                time.sleep(7)
                continue
            if not signed_in and re.search(r'password|user.?name|sign in|log in', words, re.I):
                if re.search(r'password', words, re.I) and "desktop" in words.lower():
                    write("OpenSesame")
                else:
                    write("desktop")
                    time.sleep(1)
                    write("OpenSesame")
                signed_in = True
                time.sleep(7)
                continue
            # Xfce's Run Program dialog starts a real terminal on the guest display.
            keys("38", "3c", "bc", "b8")
            time.sleep(2)
            write("xterm -geometry 76x18 -fn 10x20")
            time.sleep(3)
            marker = "DESKTOP" + ("FIRST" if number == 1 else "AGAIN")
            condition = "touch ~/.otherbsd-test" if number == 1 else "test -f ~/.otherbsd-test"
            # Change the real terminal's background only if the guest-side checks succeed.
            # This also gives a legible signal when a guest's bitmap font is hard for OCR.
            color = "6a3d9a" if number == 1 else "087f5b"
            write(f'test -n "$DISPLAY" && pgrep -x xfce4-panel >/dev/null && {condition} && sync'
                  + f" && printf '\\033]11;#{color}\\007' && echo DESK" + '"TOP"' + marker[7:])
            time.sleep(2)
            terminal = evidence / f"terminal-{number}.png"
            _, result = capture(terminal)
            with Image.open(terminal) as screenshot:
                target_color = tuple(bytes.fromhex(color))
                color_count = screenshot.convert("RGB").getcolors(screenshot.width * screenshot.height)
                changed_terminal = any(value == target_color and count >= 10000 for count, value in color_count)
            if changed_terminal or any(re.sub(r"\s+", "", line).upper() == marker for line in result.splitlines()):
                write("exit")
                time.sleep(2)
                if number == 1 or edition == "redbsd":
                    background = evidence / ("desktop.png" if number == 1 else "desktop-2.png")
                    capture(background)
                    if edition == "redbsd":
                        with Image.open(background) as screen:
                            width, height = screen.size
                            center = screen.convert("RGB").crop((width // 5, height // 5, 4 * width // 5, 4 * height // 5))
                            red, green, blue = ImageStat.Stat(center).mean
                        if red < 1.5 * max(green, blue):
                            raise RuntimeError("The RedBSD wallpaper was not displayed")
                return result
            print("Terminal OCR:", result[-750:], flush=True)
            if "xterm" in result.lower():
                write("exit")
            keys("01", "81")
            attempts += 1
        time.sleep(7)
    if not native:
        # Read display-manager diagnostics only on this disposable test disk.
        keys("1d", "38", "3b", "bb", "b8", "9d")
        time.sleep(2)
        enter()
        time.sleep(1)
        write("root")
        time.sleep(1)
        write("CheckOut_TheCrumbs.org")
        time.sleep(2)
        write("sh")
        time.sleep(1)
        for number, command in enumerate((
                "ps ax | grep -E 'sddm|Xorg|slim|mlogind|xfce4' | head -14",
                "grep -E '[(](EE|WW)[)]' /var/log/Xorg.0.log | tail -16",
                "tail -14 /var/log/sddm.log /var/log/slim.log /var/log/mlogind.log 2>/dev/null")):
            write("clear")
            write(command)
            time.sleep(2)
            _, result = capture(evidence / f"display-diagnostic-{number}.png")
            print("Guest display log:", result[-2100:], flush=True)
    raise RuntimeError(f"No verified {edition} desktop on boot {number}. Last screen:\n{last}")


def main():
    edition, location = sys.argv[1:]
    work = Path(location).resolve()
    master = work / (edition + "-amd64.vdi")
    file_bytes = master.stat().st_size
    checksum = (work / "archive" / "VDI.sha256").read_text().split()[0]
    evidence = work / "evidence"
    evidence.mkdir()
    os.environ["VBOX_USER_HOME"] = str(work / "vbox-profile")
    firmware, ram = CONFIG[edition]
    graphics = "vboxvga" if edition in ("nextbsd", "gershwin") else "vmsvga"
    # The archive is the independent master. VirtualBox opens only its disposable extraction.
    vbox("createvm", "--name", NAME, "--ostype", "FreeBSD_64", "--basefolder", work / "machines", "--register")
    try:
        vbox("modifyvm", NAME, "--cpus", "1", "--memory", ram, "--ioapic", "on", "--firmware", firmware,
             "--graphicscontroller", graphics, "--vram", "128", "--accelerate-3d", "off", "--usb-ohci", "on",
             "--mouse", "usbtablet", "--nic1", "nat", "--nictype1", "82540EM", "--cableconnected1", "on",
             "--boot1", "disk", "--boot2", "none", "--boot3", "none", "--boot4", "none")
        vbox("storagectl", NAME, "--name", "SATA", "--add", "sata", "--controller", "IntelAhci", "--portcount", "1")
        vbox("storageattach", NAME, "--storagectl", "SATA", "--port", "0", "--device", "0", "--type", "hdd",
             "--medium", master)
        observations = []
        for number in (1, 2):
            vbox("startvm", NAME, "--type", "headless")
            observations.append(check(edition, evidence, number))
            control("acpipowerbutton")
            for _ in range(18):
                time.sleep(2)
                if vm_state(NAME) == "poweroff":
                    break
            else:
                vbox("controlvm", NAME, "poweroff", quiet=True)
                if vm_state(NAME) != "poweroff":
                    raise RuntimeError("VirtualBox could not power off the verified session")
        proof = f"VirtualBox {vbox('--version').strip()} · {edition} · {ram} MiB · 1 vCPU · {firmware}\n"
        proof += f"Two disk-only boots. {graphics.upper()}, 128 MiB VRAM, 3D off, USB Tablet, SATA/AHCI port 0, Intel 82540EM NAT.\n"
        proof += ("Both boots opened the graphical Workspace.\n" if edition in ("nextbsd", "gershwin")
                  else "Xfce ran a terminal on both boots. A file in the desktop account survived the restart.\n")
        proof += f"Original VDI size: {file_bytes} bytes. Virtual capacity: 40 GiB.\n"
        proof += f"Original VDI SHA-256: {checksum}\n"
        (evidence / "verification.txt").write_text(proof)
    finally:
        vbox("controlvm", NAME, "poweroff", quiet=True)
        for path in (work / "machines" / NAME / "Logs").glob("VBox.log*"):
            shutil.copyfile(path, evidence / path.name)
        vbox("unregistervm", NAME, quiet=True)
        vbox("closemedium", "disk", master, quiet=True)


if __name__ == "__main__":
    main()
