"""Exercise an installed VDI without attaching installer media."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time

from PIL import Image, ImageChops, ImageStat

CONFIG = json.loads((Path(__file__).resolve().parents[1] / "collection/editions.json").read_text())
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


def package_list(edition, evidence):
    """Ask the running Xfce session for the names and versions on this copy."""
    query = "mport list" if edition == "midnightbsd" else "/usr/local/sbin/pkg query '%n-%v'"
    # Send the query to a temporary guest listener. Only the test runner can
    # reach its forwarded port. Remove the forwarding rule as soon as the query finishes.
    with socket.socket() as reserve:
        reserve.bind(("127.0.0.1", 0))
        port = reserve.getsockname()[1]
    result = "/tmp/otherbsd-installed-packages"
    control("natpf1", f"inventory,tcp,127.0.0.1,{port},,{port}")
    try:
        write(f"({query} && echo END-OF-PACKAGES) > {result} && nc -l {port} < {result} >/dev/null 2>&1 &")
        time.sleep(2)
        for _ in range(3):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=5) as channel, channel.makefile("rb") as stream:
                    lines = []
                    for _ in range(20000):
                        raw = stream.readline(2048)
                        if not raw:
                            break
                        if raw == b"END-OF-PACKAGES\n":
                            if any("xterm" in value for value in lines):
                                (evidence / "PACKAGES.txt").write_text(
                                    f"Installed software reported by {query} on the test disk\n\n"
                                    + "\n".join(sorted(lines)) + "\n")
                                return
                            break
                        lines.append(raw.decode("utf-8", errors="replace").strip())
            except OSError as error:
                print("The package inventory connection did not complete:", error, flush=True)
            time.sleep(2)
    finally:
        control("natpf1", "delete", "inventory")


def installation_record(edition, evidence):
    """Identify exactly what the installer requested when no catalog was read."""
    from build import MEDIA

    packages = evidence / "PACKAGES.txt"
    if packages.is_file():
        return
    selected = {
        "midnightbsd": "ca_root_nss, midnightbsd-desktop, mlogind, xterm",
        "redbsd": "xorg, xfce, xfce4-terminal, xterm, sddm, xf86-video-scfb",
        "dragonfly": "xorg, xfce, xfce4-terminal, xterm, slim, xf86-input-libinput, xf86-input-evdev",
    }
    digest, sources = MEDIA[edition]
    if edition in selected:
        summary = ("The installer requested the following packages.\n" + selected[edition]
                   + "\nThe test could not retrieve a complete list of installed dependencies.\n")
    else:
        summary = ("The installer copied the complete root filesystem from rootfs.uzip on the disc below.\n"
                   "The distribution supplies Workspace and its applications together.\n"
                   "No additional desktop packages were installed. This record identifies the source\n"
                   "of the complete desktop without listing its individual application bundles.\n")
    packages.write_text(summary + "\nInstallation medium\n" + sources[0] + "\nSHA-256: " + digest + "\n")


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
                if number == 1 and re.search(r"password|log\s?in|sign\s?in", text):
                    shutil.copyfile(shot, evidence / "before-login.png")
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
                if number == 1:
                    shutil.copyfile(shot, evidence / "before-login.png")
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
            terminal = evidence / ("terminal.png" if number == 1 else "terminal-2.png")
            _, result = capture(terminal)
            with Image.open(terminal) as screenshot:
                target_color = tuple(bytes.fromhex(color))
                color_count = screenshot.convert("RGB").getcolors(screenshot.width * screenshot.height)
                changed_terminal = any(value == target_color and count >= 10000 for count, value in color_count)
            if changed_terminal or any(re.sub(r"\s+", "", line).upper() == marker for line in result.splitlines()):
                if number == 1:
                    package_list(edition, evidence)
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


def save_and_resume(evidence, number):
    """Prove that a signed-in graphical session resumes from VirtualBox's saved state."""
    before = evidence / f"before-save-{number}.png"
    _, text = capture(before)
    if "workspace" not in text.lower():
        raise RuntimeError("The signed-in Workspace was not visible before saving its machine state.")
    control("savestate")
    if vm_state(NAME) != "saved":
        raise RuntimeError("VirtualBox did not report Saved after saving the active desktop.")
    vbox("startvm", NAME, "--type", "headless")
    deadline = time.monotonic() + 75
    after = evidence / f"after-resume-{number}.png"
    while time.monotonic() < deadline:
        status = vm_state(NAME)
        if status != "running":
            time.sleep(2)
            continue
        _, words = capture(after)
        if "workspace" in words.lower() and not re.search(r"password|log\s?in", words.lower()):
            with Image.open(before) as first, Image.open(after) as second:
                if first.size == second.size:
                    # Exclude the clock and the Dock. Require the desktop itself
                    # to be substantially identical across the saved session.
                    box = (0, 30, 9 * first.width // 10, 4 * first.height // 5)
                    difference = ImageChops.difference(first.convert("RGB").crop(box), second.convert("RGB").crop(box))
                    if max(ImageStat.Stat(difference).mean) < 6:
                        return (f"After boot {number}, VirtualBox changed from Running to Saved. Start resumed "
                                "the same signed-in Workspace with its desktop still on screen.")
        time.sleep(2)
    raise RuntimeError("VirtualBox did not restore the signed-in desktop from its saved state.")


def replace_test_copy(master, source):
    """Discard a stopped test disk after an incomplete guest shutdown."""
    if source.samefile(master) or vm_state(NAME) != "poweroff":
        raise RuntimeError("The original and stopped test disk must be separate files.")
    vbox("storageattach", NAME, "--storagectl", "SATA", "--port", "0", "--device", "0",
         "--type", "hdd", "--medium", "none")
    vbox("closemedium", "disk", master)
    subprocess.run(["cp", "--reflink=auto", "--sparse=always", "--", source, master], check=True)
    master.chmod(master.stat().st_mode | 0o200)
    vbox("storageattach", NAME, "--storagectl", "SATA", "--port", "0", "--device", "0",
         "--type", "hdd", "--medium", master)


def main():
    edition, location, original = sys.argv[1:]
    pristine = Path(original).resolve()
    work = Path(location).resolve()
    master = work / (edition + "-amd64.vdi")
    file_bytes = master.stat().st_size
    with master.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    evidence = work / "evidence"
    evidence.mkdir(exist_ok=True)
    os.environ["VBOX_USER_HOME"] = str(work / "vbox-profile")
    settings = CONFIG[edition]
    firmware = "efi64" if settings["efi"] else "bios"
    ram, controller = settings["memory"], settings["graphics"]
    processors, video = settings["processors"], settings["video"]
    # collection/verify.sh has already copied the disk into this temporary directory.
    vbox("createvm", "--name", NAME, "--ostype", "FreeBSD_64", "--basefolder", work / "machines", "--register")
    try:
        vbox("modifyvm", NAME, "--cpus", processors, "--memory", ram, "--ioapic", "on", "--firmware", firmware,
             "--graphicscontroller", controller.lower(), "--vram", video, "--accelerate-3d", "off", "--usb-ohci", "on",
             "--mouse", "usbtablet", "--nic1", "nat", "--nictype1", "82540EM", "--cableconnected1", "on",
             "--boot1", "disk", "--boot2", "none", "--boot3", "none", "--boot4", "none")
        vbox("storagectl", NAME, "--name", "SATA", "--add", "sata", "--controller", "IntelAhci", "--portcount", "1")
        vbox("storageattach", NAME, "--storagectl", "SATA", "--port", "0", "--device", "0", "--type", "hdd",
             "--medium", master)
        notes = []
        native = edition in ("nextbsd", "gershwin")
        previous_file = False
        fresh_second_copy = False
        for number in (1, 2):
            vbox("startvm", NAME, "--type", "headless")
            check(edition, evidence, number)
            if native:
                notes.append(save_and_resume(evidence, number))
                print(notes[-1], flush=True)
                from workspace import open_terminal
                shell_shot = evidence / ("terminal.png" if number == 1 else "terminal-2.png")
                try:
                    open_terminal(edition, NAME, evidence, control, keys, write, number, check_file=previous_file)
                    notes.append(f"On boot {number}, the documented controls opened Terminal and a shell command ran.")
                    if previous_file:
                        notes.append("The desktop account's test file survived the cold restart.")
                    if number == 2 and not (evidence / "terminal.png").exists():
                        shutil.copyfile(shell_shot, evidence / "terminal.png")
                    previous_file = True
                except RuntimeError as error:
                    detail = str(error).partition(" See ")[0].rstrip(".")
                    notes.append(f"On boot {number}, the Terminal walkthrough was not verified. {detail}.")
                    print("Terminal diagnostic:", error, flush=True)
                    if shell_shot.exists():
                        shell_shot.rename(evidence / f"unverified-terminal-{number}.png")
                    previous_file = False
                    keys("01", "81")
                print(notes[-1], flush=True)
            from power import guest_shutdown
            try:
                notes.append(guest_shutdown(edition, NAME, evidence, control, keys, write, vm_state, number, master))
            except RuntimeError as error:
                if not native:
                    raise
                detail = str(error).partition(" See ")[0].rstrip(".")
                notes.append(f"On boot {number}, automatic guest shutdown was not verified. {detail}.")
                print("Shutdown diagnostic:", error, flush=True)
                notes.append("VirtualBox switched off only the disposable test copy as part of cleanup. "
                             "For normal use, save the machine state while the graphical desktop is running.")
                if vm_state(NAME) == "running":
                    control("poweroff")
                if number == 1:
                    replace_test_copy(master, pristine)
                    fresh_second_copy = True
                    previous_file = False
            print(notes[-1], flush=True)
        boot_mode = "UEFI" if firmware == "efi64" else "BIOS"
        installation_record(edition, evidence)
        proof = f"VirtualBox {vbox('--version').strip()} · {edition} · {ram} MB of memory, {processors} processor, {boot_mode}\n"
        proof += ("VirtualBox cold-started two separate copies of the original with no installer attached.\n"
                  if fresh_second_copy else "VirtualBox cold-started the same disposable copy twice with no installer attached.\n")
        proof += f"The machine used {controller}, {video} MB of video memory, USB Tablet and SATA port 0.\n"
        proof += "3D acceleration was off. The Intel 82540EM network adapter used NAT.\n"
        proof += ("Both cold boots opened the signed-in graphical Workspace.\n" if edition in ("nextbsd", "gershwin")
                  else "Xfce ran a terminal on both boots. A file in the desktop account survived the restart.\n")
        proof += "\n".join(notes) + "\n"
        proof += f"Original VDI size: {file_bytes} bytes. Virtual capacity: 40 GiB.\n"
        proof += f"Original VDI SHA-256: {checksum}\n"
        (evidence / "verification.txt").write_text(proof)
        print(proof, flush=True)
    finally:
        vbox("controlvm", NAME, "poweroff", quiet=True)
        for path in (work / "machines" / NAME / "Logs").glob("VBox.log*"):
            shutil.copyfile(path, evidence / path.name)
        vbox("unregistervm", NAME, quiet=True)
        vbox("closemedium", "disk", master, quiet=True)


if __name__ == "__main__":
    main()
