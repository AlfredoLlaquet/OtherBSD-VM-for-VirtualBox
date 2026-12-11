"""Use the same visible controls as a reader, with the VirtualBox USB Tablet."""
from contextlib import contextmanager
from functools import cache
import time

from power import words_on_screen


@cache
def virtualbox_manager():
    # VirtualBoxManager.__del__ shuts down the process-wide XPCOM bindings.
    # Retain this manager for both boots, opening and closing one console session at a time.
    from vboxapi import VirtualBoxManager
    return VirtualBoxManager()


@contextmanager
def pointer(machine):
    manager = virtualbox_manager()
    session = manager.openMachineSession(manager.getVirtualBox().findMachine(machine))

    def event(x, y, buttons=0, wheel=0):
        session.console.mouse.putMouseEventAbsolute(int(x) + 1, int(y) + 1, wheel, 0, buttons)

    def click(x, y, count=1):
        event(x, y)
        for _ in range(count):
            event(x, y, 1)
            time.sleep(.045)
            event(x, y)
            time.sleep(.06)

    try:
        yield click, event
    finally:
        manager.closeMachineSession(session)


def label(words, names, bounds):
    left, top, right, bottom = bounds
    return next(((x, y) for w, x, y in words if w in names and left <= x <= right and top <= y <= bottom), None)


def system_sidebar(words):
    domains = label(words, {"domains"}, (240, 150, 425, 600))
    if domains:
        return label(words, {"system"}, (domains[0] - 25, domains[1] + 30, 430, domains[1] + 110))


def terminal_window(words):
    # File Viewer lists Terminal.app in the file pane and the Dock can show
    # a Terminal tooltip at the bottom. Neither is an active Terminal window.
    return (label(words, {"terminal"}, (0, 0, 200, 30))
            or label(words, {"terminal", "shell", "bash", "zsh"}, (180, 0, 970, 100))
            or label(words, {"localhost", "ttyp", "ttys"}, (0, 30, 970, 600)))


def open_terminal(edition, machine, directory, control, keyboard, write, number):
    def screen(name):
        shot = directory / (name + ".png")
        control("screenshotpng", shot)
        words = words_on_screen(shot)
        print(name, " ".join(w for w, _, _ in words), flush=True)
        return words

    def wait_for(name, identify, seconds=15):
        expiry = time.monotonic() + seconds
        while time.monotonic() < expiry:
            words = screen(name)
            item = identify(words)
            if item:
                return item
            time.sleep(2)
        raise RuntimeError("The expected control did not appear. See " + name + ".png.")

    with pointer(machine) as (click, move):
        if edition == "gershwin":
            # The Dock's tooltip identifies this tile. The upstream default is two clicks.
            click(512, 737, 2)
            move(920, 680)
        else:
            file_item = wait_for("workspace-menu-file", lambda w: label(w, {"file"}, (0, 55, 80, 90)))
            click(*file_item)
            new_window = wait_for("workspace-new-window", lambda w: label(w, {"new"}, (231, 20, 350, 50)))
            click(*new_window)
            # Selecting New Window can leave the File submenu open. System is below
            # that menu in the File Viewer sidebar. Read its location under Domains.
            system = wait_for("workspace-domains", system_sidebar)
            click(*system)
            time.sleep(1)
            def applications_folder(words):
                return label(words, {"applications", "pplications", "plications"}, (437, 120, 690, 480))
            applications = wait_for("workspace-system-folder", applications_folder)
            click(*applications, 2)
            time.sleep(1)
            # Scope the check to the file list. Its first rows contain the built-in
            # Bluetooth and Displays apps, unlike an empty Applications folder at home.
            wait_for("workspace-applications", lambda w: label(w, {"bluetooth", "bluetoothapp", "displays",
                     "displaysapp", "keyboard", "keyboardapp"}, (438, 125, 690, 625)))
            for attempt in range(10):
                items = screen("workspace-applications-list")
                terminal = label(items, {"terminal", "terminalapp"}, (437, 125, 690, 625))
                if terminal:
                    click(*terminal, 2)
                    move(920, 680)
                    break
                move(640, 500, wheel=3)
                time.sleep(.5)
            else:
                raise RuntimeError("Terminal did not appear in the system Applications list.")
        wait_for("workspace-terminal-open", terminal_window, seconds=40)
        # A split command makes the marker appear only in shell output, never in the input.
        condition = "touch ~/.otherbsd-test" if number == 1 else "test -f ~/.otherbsd-test"
        write("clear")
        write(condition + " && sync && printf 'WORK%s\\n' DESK")
        def shell_result(words):
            return any(w == "workdesk" for w, _, _ in words)
        wait_for("terminal" if number == 1 else "terminal-2", shell_result, seconds=12)
        write("exit")
        time.sleep(1)
        # Reactivate Workspace outside the File Viewer window and both Docks.
        click(900, 700)
        time.sleep(1)
