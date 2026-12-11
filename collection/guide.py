"""Write the printable instructions for one installed VirtualBox disk."""
import json
from pathlib import Path
import re
import sys
import textwrap

PROFILES = json.loads(Path(__file__).with_name("editions.json").read_text())
TERMINALS = {'midnightbsd': 'To open a terminal, press Alt+F2, type xterm and press Enter.',
 'nextbsd': 'In the Workspace menu, choose File > New Window. In the File Viewer sidebar, '
            'click System under Domains. In the list on the right, double-click Applications. '
            'Double-click Terminal.app. Scroll down in the list if you do not see it.',
 'gershwin': 'Double-click the black Terminal icon in the middle of the Dock at the bottom of the screen.',
 'dragonfly': 'To open a terminal, press Alt+F2, type xterm and press Enter.',
 'redbsd': 'To open a terminal, press Alt+F2, type xterm and press Enter.'}
AUTOMATIC = ['midnightbsd', 'dragonfly', 'redbsd']
WORKSPACE = ['nextbsd', 'gershwin']


def write(text):
    """Wrap paragraphs while keeping the steps and long filenames intact."""
    for line in text.strip().splitlines():
        indent = "   " if re.match(r"^\d+\. ", line) else ""
        print(textwrap.fill(line, width=80, subsequent_indent=indent,
                            break_long_words=False, break_on_hyphens=False))
    print()


def main(edition, filename):
    profile = PROFILES[edition]
    os_name = profile["os"]
    name = profile["name"]
    base = filename.removesuffix(".vdi")
    efi = "Check Use EFI." if profile["efi"] else "Leave Use EFI unchecked."
    account = "nomad" if edition == "nomadbsd" else "desktop"
    write(f"""
{name} for VirtualBox

Created and directed by Alfredo Llaquet-Alsina. Implemented by ChatGPT.

The operating system and desktop are already installed. You need VirtualBox 7.2 on a 64-bit Intel or AMD computer. These instructions use the English menus.

Download and extract your virtual disk

1. Download {base}.zip and any numbered parts with the same name ending in .z01, .z02 and so on. Save them together in one folder.
2. Open {base}.zip and extract all six files. For a split ZIP, use a program that supports split ZIP files, such as 7-Zip. Extract the archive just once.
3. Keep {filename} in a permanent folder. VirtualBox will use that same file every time you start the machine.

On a FreeBSD host, you can install 7-Zip as root with pkg install 7-zip. To extract this edition, open a terminal in the folder containing the downloaded files and run:
7zz x {base}.zip

If you have already extracted the disk, start here.

Create your virtual machine

1. Open VirtualBox Manager. Click Home, then Preferences. Select Expert and click OK.
2. On the Home toolbar, click New.
3. Under Virtual machine name and operating system, enter a VM Name, such as {name}. Leave ISO Image empty.
4. Choose BSD for OS, {os_name} for OS Distribution and {os_name} (64-bit) for OS Version.
5. Expand Specify virtual hardware. Set Base Memory to {profile['memory']} MB and Number of CPUs to {profile['processors']}.
6. {efi}
7. Expand Specify virtual hard disk. Select Use an Existing Virtual Hard Disk File.
8. Click the folder button beside the disk list. In the Hard Disk Selector, click Add.
9. Find {filename} in the folder where you extracted it. Select the disk and click Open.
10. Select the disk in the Hard Disk Selector and click Choose.
11. Click Finish. Your new machine appears in VirtualBox Manager. Leave the machine powered off.

Configure your virtual machine

1. Select the new machine and click Settings. Open Storage.
2. Under Devices, look for a SATA controller. If you see only Controller: IDE, click Add Controller (the leftmost icon below the list) and choose AHCI (SATA).
3. If {filename} is under Controller: IDE, click the disk, then drag it onto Controller: AHCI. Leave the empty optical drive on IDE.
4. Click the disk. Check that Hard Disk shows SATA Port 0. This should be the only hard disk.
5. Open USB. Enable the USB controller and select USB 1.1 (OHCI) Controller.
6. Open System > Motherboard. Select USB Tablet for Pointing Device and check I/O APIC. {"Check UEFI." if profile['efi'] else "Leave UEFI unchecked."}
7. Open Display > Screen. Choose {profile['graphics']} for Graphics Controller. Set Video Memory to {profile['video']} MB and turn off 3D Acceleration.{(' VirtualBox may warn about the graphics controller. Keep VBoxVGA for this disk.' if profile['graphics'] == 'VBoxVGA' else '')}
8. Open Network > Adapter 1. Check Enable Network Adapter. Choose NAT in the Attached to list. Choose Intel PRO/1000 MT Desktop (82540EM) for Adapter Type and check Virtual Cable Connected.
9. Click OK to save the settings.

Start your virtual machine

Select the machine in VirtualBox Manager and click Start. Wait for the graphical desktop or sign-in screen. Click inside the window before typing.
""")
    shutdown = ("Save your work. Open a terminal, type su - and press Enter. Enter the administrator "
                "password you set. If you have not changed it, enter CheckOut_TheCrumbs.org. "
                "Run the following command and wait until VirtualBox Manager shows Powered Off.\n"
                "/sbin/sysctl hw.efi.poweroff=0 && /sbin/shutdown -p now\n"
                "The first command selects a power-off method that works in VirtualBox. The setting "
                "lasts for the current session. Use the same command next time."
                if edition in ("redbsd", "midnightbsd") else
                "Save your work. Use the desktop's power menu, or open a terminal, type su - and enter "
                "your new administrator password. Type shutdown -p now and press Enter. Wait until "
                "VirtualBox Manager shows Powered Off.")
    if edition in WORKSPACE:
        write(f"""
Sign in and change your password

{("NextBSD signs you in automatically as admin and opens Workspace. The initial password is blank." if edition == "nextbsd" else "At the sign-in screen, enter admin as the username. Leave Password blank and press Enter. Gershwin then opens Workspace.")}

{TERMINALS[edition]}
Type passwd and press Enter. If asked for the current password, press Enter. Type your new password twice as prompted. The terminal does not display the characters you type.

Save your NextBSD session

Save your work and leave the desktop running. Close the virtual machine window. In the Close Virtual Machine dialog, select Save the machine state and click OK. Wait until VirtualBox Manager shows Saved. You can now turn off your computer.
Next time, select the same machine in VirtualBox Manager and click Start. The saved desktop reappears. Keep your machine folder and its VDI together. VirtualBox saves the machine's memory separately from the VDI.
{("On Gershwin, the clock kept running after the desktop resumed. The test did not confirm that the mouse or keyboard worked after resume. The Terminal instructions above worked from a fresh start. Change your password in that first session." if edition == "gershwin" else "On NextBSD Desktop, the tester opened Terminal.app and ran a command after the desktop resumed.")}
The guest's own Shut Down command can leave the virtual machine running. A dark screen or a pause in console messages does not confirm that the guest has finished writing to disk.
""")
    else:
        if edition in AUTOMATIC:
            sign_in = (f"The system takes you straight to the desktop and signs you in as {account}. "
                       "If you see a sign-in screen, use that username and the initial password OpenSesame.")
        else:
            sign_in = ("At the sign-in screen, enter desktop as the username and press Enter. "
                       "Type OpenSesame as the password and press Enter again.")
        write(f"""
Sign in and change your passwords

{sign_in}
The initial keyboard layout is US English. Passwords are case-sensitive. Both initial passwords are public. Change them before you allow anyone to connect to the machine over a network.

{TERMINALS[edition]}

In the terminal, press Enter after each command or password. You will not see the characters as you type a password.

1. Type passwd to change the password for {account}. Enter OpenSesame if asked for your current password. Enter your new password twice.
2. Type su - and enter the initial administrator password, CheckOut_TheCrumbs.org
3. Type passwd again. You are now changing the password for root, the administrator. Type the new password twice.
4. Type exit to return to your account.

Shut down your virtual machine

{shutdown}
""")
    if edition == "gnome":
        setting = ("turn off Automatic Screen Blank under Power Saving" if os_name == "OpenBSD"
                   else "set Screen Blank to Never")
        write(f"If GNOME keeps returning to the lock screen after you sign in, open Settings > Power and {setting} as soon as you reach the desktop.")
    write(f"""
Troubleshooting

If VirtualBox reports that it cannot find a bootable disk, turn off the machine. Check that {filename} is on SATA Port 0 and that UEFI is {"on" if profile['efi'] else "off"}.
If the display stays black, check the graphics controller, video memory and 3D setting in step 7 under Configure your virtual machine.
If the machine stops responding, open the Machine menu. If Pause has a check mark, click Pause to resume.

Checking the download

SHA256SUMS-downloads.txt on the release page lists one SHA-256 checksum for each part of the ZIP. SHA256SUMS inside the ZIP lists the checksum of {filename}. Check the disk before you start it for the first time. Starting the machine writes to the disk and changes its checksum.

Full instructions and screenshots
https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/blob/development/README.md
""")


if __name__ == "__main__":
    main(*sys.argv[1:])
