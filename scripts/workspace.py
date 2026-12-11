"""Use the same visible controls as a reader, with the VirtualBox USB Tablet."""
from contextlib import contextmanager
import time

from power import words_on_screen


@contextmanager
def pointer(machine):
    from vboxapi import VirtualBoxManager

    manager = VirtualBoxManager()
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


def open_terminal(edition, machine, directory, control, keyboard, write, number):
    def screen(name):
        shot = directory / (name + ".png")
        control("screenshotpng", shot)
        words = words_on_screen(shot)
        print(name, " ".join(w for w, _, _ in words), flush=True)
        return words

    def find(words, text, where=lambda x, y: True):
        for word, x, y in words:
            if word == text and where(x, y):
                return x, y
        raise RuntimeError(f"The visible Workspace screen did not show {text!r}.")

    with pointer(machine) as (click, move):
        if edition == "gershwin":
            # The initial 1024 × 768 display has Terminal at the center of the Dock.
            click(512, 737)
        else:
            def submenu(parent, item):
                menu = screen("workspace-menu-" + parent)
                x, y = find(menu, parent, lambda x, y: x < 170 and y < 280)
                move(x, y)
                time.sleep(.8)
                for attempt in range(3):
                    menu = screen("workspace-submenu-" + parent)
                    try:
                        hit = find(menu, item, lambda x, y: x > 170)
                    except RuntimeError:
                        click(x, y)
                        time.sleep(.7)
                        continue
                    click(*hit)
                    time.sleep(1)
                    return
                raise RuntimeError(f"The {parent} menu did not show {item!r}.")
            submenu("file", "new")
            submenu("go", "folder")
            dialog = screen("workspace-folder-dialog")
            find(dialog, "folder", lambda x, y: x > 170)
            # Replace the prefilled path. Backspace repeatedly also works if a toolkit
            # selects the whole field on entry or uses a different Select All shortcut.
            keyboard("e0", "4f", "e0", "cf")
            for _ in range(3):
                keyboard(*(["0e", "8e"] * 16))
            write("/System/Applications")
            time.sleep(1)
            apps = screen("workspace-applications")
            for attempt in range(15):
                hits = [(x, y) for w, x, y in apps if w.startswith("terminal") and x > 140 and y > 45]
                if hits:
                    x, y = hits[0]
                    click(x, y, 2)
                    break
                candidates = [(x, y) for w, x, y in apps if x > 250 and y > 90 and len(w) > 4]
                x, y = candidates[-1] if candidates else (610, 380)
                move(x, y, wheel=3)
                time.sleep(.4)
                apps = screen("workspace-applications-" + str(attempt + 1))
            else:
                raise RuntimeError("Terminal did not appear in the Applications folder.")
        time.sleep(3)
        screen("workspace-terminal-open")
        # A split command makes the marker appear only in shell output, never in the typed input.
        condition = "touch ~/.otherbsd-test" if number == 1 else "test -f ~/.otherbsd-test"
        write("clear")
        write(condition + " && sync && printf 'WORK%s\\n' DESK")
        time.sleep(1)
        result = screen("terminal" if number == 1 else "terminal-2")
        if not any(w == "workdesk" for w, _, _ in result):
            raise RuntimeError("Could not verify the shell result on the Terminal screen.")
        write("exit")
        time.sleep(1)
        # Activate Workspace again to make its menu available for shutdown.
        click(900, 550)
        time.sleep(1)
