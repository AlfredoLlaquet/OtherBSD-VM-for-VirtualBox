"""Ask the installed desktop to shut down. Save what the guest actually did."""
import csv
import io
import os
from pathlib import Path
import re
import subprocess
import time


def words_on_screen(image):
    result = subprocess.run(["tesseract", str(image), "stdout", "--psm", "11", "tsv"],
                            capture_output=True, text=True, timeout=30, check=True,
                            env={**os.environ, "OMP_THREAD_LIMIT": "1"})
    rows = csv.DictReader(io.StringIO(result.stdout), delimiter="\t", quoting=csv.QUOTE_NONE)
    return [(re.sub("[^a-z]", "", row["text"].lower()),
             int(row["left"]) + int(row["width"]) // 2, int(row["top"]) + int(row["height"]) // 2)
            for row in rows if row["level"] == "5" and row["text"].strip()]


def shutdown_buttons(words):
    buttons = [(x, y) for word, x, y in words if word in ("shutdown", "poweroff")]
    for word, x, y in words:
        if word == "shut" and any(w == "down" and x < x2 < x + 110 and abs(y2-y) < 8 for w, x2, y2 in words):
            buttons.append((x, y))
    return buttons


def workspace_shutdown(edition, machine, evidence, screenshot, state):
    from workspace import pointer

    with pointer(machine) as (click, _):
        # NextBSD leaves its Workspace menu open. Gershwin puts its commands under ⌘.
        if edition == "gershwin":
            click(25, 10)
            time.sleep(1)
        menu = evidence / "shutdown-menu.png"
        screenshot(menu)
        buttons = shutdown_buttons(words_on_screen(menu))
        if not buttons:
            if edition == "nextbsd":
                click(900, 700)
                time.sleep(.5)
            click(25, 10)
            time.sleep(1)
            screenshot(menu)
            buttons = shutdown_buttons(words_on_screen(menu))
        if not buttons:
            raise RuntimeError(f"No Shut Down command in the {edition} menu. See shutdown-menu.png.")
        click(*buttons[0])
        time.sleep(2)
        for attempt in range(8):
            if state(machine) == "poweroff":
                return
            dialog = evidence / "shutdown-confirmation.png"
            try:
                screenshot(dialog)
            except RuntimeError:
                if state(machine) == "poweroff":
                    return
                raise
            words = words_on_screen(dialog)
            # Ignore background menu entries. The confirmation is a separate window.
            cancel = next(((x, y) for word, x, y in words if word == "cancel" and x > 170), None)
            if edition == "nextbsd" and cancel and any(word == "unsaved" for word, _, _ in words):
                # The blue Shut Down button is marked with a Return arrow.
                # Its white-on-blue label often disappears during text recognition.
                subprocess.run(["VBoxManage", "controlvm", machine, "keyboardputscancode", "1c", "9c"], check=True)
                return
            choices = [(x, y) for x, y in shutdown_buttons(words)
                       if cancel and abs(y-cancel[1]) < 22 and x > 170]
            if not choices and any(w in ("shutdown", "shut", "sure") for w, _, _ in words):
                choices = [(x, y) for w, x, y in words if w in ("ok", "yes") and x > 170]
            if choices:
                # The actual button is below the dialog's explanatory text.
                click(*max(choices, key=lambda point: point[1]))
                return
            if not cancel and any(w == "restart" for w, _, _ in words):
                # The menu item can be highlighted after a missed click. Retry
                # only while the original menu remains on the screen.
                click(*buttons[0])
            print(f"Waiting for the {edition} shutdown dialog ({attempt + 1}).", flush=True)
            time.sleep(2)
        raise RuntimeError(f"No shutdown button in the {edition} confirmation dialog.")


def guest_shutdown(edition, name, evidence, control, keyboard, write, state, number, disk):
    def screenshot(path):
        control("screenshotpng", path)

    root_offset = None
    if edition in ("nextbsd", "gershwin"):
        from ufs_shutdown import filesystem_offset, clean_flag
        root_offset = filesystem_offset(disk)
        active = clean_flag(disk, root_offset)
        print(f"Before shutdown, the mounted UFS root has fs_clean={active}.", flush=True)
        workspace_shutdown(edition, name, evidence, screenshot, state)
        method = "the desktop's Shut Down command"
    else:
        keyboard("38", "3c", "bc", "b8")  # Alt+F2 opens the Xfce application finder.
        time.sleep(2)
        write("xterm -geometry 76x18 -fn 10x20")
        time.sleep(3)
        write("su -")
        time.sleep(2)
        write("CheckOut_TheCrumbs.org")
        time.sleep(2)
        if edition in ("midnightbsd", "redbsd"):
            # Avoid the EFI shutdown call that remained stuck after syncing and detaching USB.
            write("/sbin/sysctl hw.efi.poweroff=0 && /sbin/shutdown -p now")
            method = "shutdown -p now with hw.efi.poweroff set to 0 in an administrator terminal"
        else:
            write("/sbin/shutdown -p now")
            method = "shutdown -p now in an administrator terminal"

    deadline = time.monotonic() + 150
    synced, halted = False, False
    clean_since = None
    while time.monotonic() < deadline:
        status = state(name)
        if status == "poweroff":
            return f"After boot {number}, {method} powered off the virtual machine."
        if status != "running":
            raise RuntimeError(f"Unexpected VirtualBox state during shutdown: {status}")
        shot = evidence / f"shutdown-{number}.png"
        try:
            screenshot(shot)
        except RuntimeError:
            if state(name) == "poweroff":
                continue
            raise
        words = " ".join(w for w, _, _ in words_on_screen(shot))
        synced = synced or bool(re.search(r"buffers? sync(?:ed|hed)|disks? sync(?:ed|hed)", words))
        halted = halted or bool(re.search(r"system (?:has )?halted|press any key to reboot|system is halted", words))
        # Some NextBSD kernels leave only launchd's last console line visible.
        # Before permitting host power-off, require the guest's "userspace
        # shutdown finished" and kernel halt request on screen, then separately
        # prove that its live root changed from mounted/dirty to clean on disk.
        finished = "userspace shutdown finished" in words and ("rbhalt" in words or "rbhalti" in words)
        if root_offset is not None and active == 0 and finished and clean_flag(disk, root_offset) == 1:
            if clean_since is None:
                clean_since = time.monotonic()
            elif time.monotonic() - clean_since >= 20:
                control("poweroff")
                return (f"After boot {number}, {method} finished shutting down userspace and requested "
                        "a kernel halt. The UFS root changed from mounted (fs_clean=0) to clean "
                        "(fs_clean=1) and remained clean for 20 seconds. VirtualBox then switched off the machine.")
        else:
            clean_since = None
        if synced and halted:
            control("poweroff")
            return (f"After boot {number}, the guest reported that its disks were synced and the system "
                    f"had halted after {method}. VirtualBox then switched off the halted machine.")
        time.sleep(3)
    raise RuntimeError(f"The guest did not finish shutting down after {method}. See {shot.name}.")
