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
    from vboxapi import VirtualBoxManager

    manager = VirtualBoxManager()
    session = manager.openMachineSession(manager.getVirtualBox().findMachine(machine))

    def click(x, y):
        # The SDK uses guest pixel coordinates starting at 1 for an absolute pointing device.
        mouse = session.console.mouse
        for button in (0, 1, 0):
            mouse.putMouseEventAbsolute(x + 1, y + 1, 0, 0, button)
            time.sleep(0.15)

    try:
        # NextBSD leaves its Workspace menu open. Gershwin puts its commands under ⌘.
        if edition == "gershwin":
            click(25, 10)
            time.sleep(1)
        menu = evidence / "shutdown-menu.png"
        screenshot(menu)
        buttons = shutdown_buttons(words_on_screen(menu))
        if not buttons:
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
            choices = [(x, y) for x, y in shutdown_buttons(words) if x > 170]
            if not choices and any(w in ("shutdown", "shut", "sure") for w, _, _ in words):
                choices = [(x, y) for w, x, y in words if w in ("ok", "yes") and x > 170]
            if choices:
                # The actual button is below the dialog's explanatory text.
                click(*max(choices, key=lambda point: point[1]))
                return
            print(f"Waiting for the {edition} shutdown dialog ({attempt + 1}).", flush=True)
            time.sleep(2)
    finally:
        manager.closeMachineSession(session)


def guest_shutdown(edition, name, evidence, control, keyboard, write, state, number):
    def screenshot(path):
        control("screenshotpng", path)

    if edition in ("nextbsd", "gershwin"):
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
        if synced and halted:
            control("poweroff")
            return (f"After boot {number}, the guest reported that its disks were synced and the system "
                    f"had halted after {method}. VirtualBox then switched off the halted machine.")
        time.sleep(3)
    raise RuntimeError(f"The guest did not finish shutting down after {method}. See {shot.name}.")
