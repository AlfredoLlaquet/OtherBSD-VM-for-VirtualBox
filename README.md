# Other BSD desktops for VirtualBox

Created and directed by **Alfredo Llaquet-Alsina**. Implemented by **ChatGPT**.

Try MidnightBSD, NextBSD, DragonFly BSD or RedBSD. NextBSD comes in two editions, one with its own desktop and one with Gershwin. Download a virtual hard disk and start the installed system in a window on your computer. Each edition is a separate download.

**Also in this collection** · [FreeBSD desktops](https://github.com/AlfredoLlaquet/FreeBSD15-VM-for-VirtualBox) · [OpenBSD 8 desktops](https://github.com/AlfredoLlaquet/OpenBSD8-VM-for-VirtualBox)

## Contents

- [Choose your desktop](#choose-your-desktop)
- [Download and extract your virtual disk](#download-and-extract-your-virtual-disk)
- [Create your virtual machine](#create-your-virtual-machine)
- [Configure your virtual machine](#configure-your-virtual-machine)
- [Start your virtual machine](#start-your-virtual-machine)
- [Sign in and change your passwords](#sign-in-and-change-your-passwords)
- [Using your edition](#using-your-edition)
  - [MidnightBSD with Xfce](#midnightbsd-with-xfce)
  - [NextBSD Desktop](#nextbsd-desktop)
  - [NextBSD with Gershwin](#nextbsd-with-gershwin)
  - [DragonFly BSD with Xfce](#dragonfly-bsd-with-xfce)
  - [RedBSD with Xfce](#redbsd-with-xfce)
- [Shut down your virtual machine](#shut-down-your-virtual-machine)
- [Troubleshooting](#troubleshooting)
- [About the Author](#about-the-author)
- [Nerd Section](#nerd-section)
  - [How the image is prepared and verified](#how-the-image-is-prepared-and-verified)
    - [From installation media to a writable disk](#from-installation-media-to-a-writable-disk)
  - [How MidnightBSD gets its own packages](#how-midnightbsd-gets-its-own-packages)
  - [Two ways to run NextBSD](#two-ways-to-run-nextbsd)
  - [What a second DragonFly boot revealed](#what-a-second-dragonfly-boot-revealed)
  - [What the RedBSD disk contains](#what-the-redbsd-disk-contains)
  - [What VirtualBox actually tests](#what-virtualbox-actually-tests)
  - [Finding the software on a powered-off disk](#finding-the-software-on-a-powered-off-disk)
  - [Checking the copy you downloaded](#checking-the-copy-you-downloaded)
  - [Maintaining the downloads](#maintaining-the-downloads)
  - [License](#license)

## Choose your desktop

You’ll need [VirtualBox](https://www.virtualbox.org/wiki/Downloads) on a 64-bit Intel or AMD computer. These disks cannot run in VirtualBox on an Apple silicon Mac or an Arm-based Windows PC. The instructions below use the English menus in VirtualBox 7.2.22. The RAM and processor settings are for one running machine.

| Edition | Desktop | RAM (MB) | Processors | Download size | Download |
| --- | --- | ---: | ---: | ---: | --- |
| MidnightBSD 4.0.9 | Xfce with Thunar and MidnightBSD’s package manager | 4096 | 1 | 1.87 GB | [ZIP](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-midnightbsd/midnightbsd-amd64.zip) |
| NextBSD 27.0.0 | NextBSD Desktop Preview with Workspace and a vertical Dock | 6144 | 1 | 0.95 GB | [ZIP](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-nextbsd/nextbsd-amd64.zip) |
| NextBSD with Gershwin | Gershwin Desktop with a menu bar and a Dock | 6144 | 1 | 2.32 GB | [.z01](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-gershwin/gershwin-amd64.z01) · [ZIP](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-gershwin/gershwin-amd64.zip) |
| DragonFly BSD 6.4.2 | Xfce with Thunar on a HAMMER2 filesystem | 4096 | 1 | 1.74 GB | [ZIP](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-dragonfly/dragonfly-amd64.zip) |
| RedBSD Nightwatch | Xfce with RedBSD’s boot graphics and wallpaper | 4096 | 1 | 2.11 GB | [ZIP](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-redbsd/redbsd-amd64.zip) |

## Download and extract your virtual disk

1. Choose one edition in the table. Allow room on your computer for both the download and the extracted disk. You can find the extracted disk size under [Using your edition](#using-your-edition). Download **every file in that row** and save them in the same folder. A small archive consists of one `.zip` file. A larger archive also has numbered parts ending in `.z01`, `.z02` and so on.
2. Open the file ending in **`.zip`**. For an archive with numbered parts, use an archive manager that supports split ZIP files, such as [7-Zip](https://www.7-zip.org/). Choose **Extract** and select a permanent folder for the six files inside.
3. In the extracted folder, find the file ending in **`.vdi`**. That is your virtual hard disk. For example, the MidnightBSD Xfce disk is named `midnightbsd-amd64.vdi`. Leave the disk in that folder once you attach it to VirtualBox. The accompanying `START-HERE.txt` gives the settings for your edition. The last link in that guide may show changes still being tested. Use this page for the current instructions and screenshots.

On a **FreeBSD host**, you can extract any edition from a terminal. If you don’t have 7-Zip, install it as root with `pkg install 7-zip`. In a terminal in your download folder, run `7zz x midnightbsd-amd64.zip` for MidnightBSD Xfce. For a different edition, use the name of its file ending in `.zip`.

To [check the copy you downloaded](#checking-the-copy-you-downloaded), compare the checksums before attaching the disk to VirtualBox. Opening the disk in VirtualBox can change its header.

## Create your virtual machine

1. Open **VirtualBox Manager**. Click **Home**, then **Preferences**. Select **Expert** and click **OK**. Expert mode lets you choose an existing disk when you create the machine.
2. On the **Home** toolbar, click **New**. The window that opens has sections you can expand.
3. Under **Virtual machine name and operating system**, enter a **VM Name**, such as **MidnightBSD Xfce**. Leave **ISO Image** empty. The disk you extracted already contains the operating system.
4. Choose **BSD** for **OS**, **FreeBSD** for **OS Distribution** and **FreeBSD (64-bit)** for **OS Version**.
5. Expand **Specify virtual hardware**. In **Base Memory**, enter the RAM value from your edition’s row above. In **Number of CPUs**, enter the processor count from the same row.
6. For DragonFly BSD, leave **Use EFI** unchecked. For the other four editions, check **Use EFI**.
7. Expand **Specify virtual hard disk**. Select **Use an Existing Virtual Hard Disk File**.
8. Click the **folder button** beside the disk list. In the **Hard Disk Selector** window, click **Add**.
9. Browse to the permanent folder you chose during extraction. Select the **`.vdi`** file and click **Open**.
10. Back in the **Hard Disk Selector**, select that disk and click **Choose**.
11. **Click Finish.** Your new machine appears in VirtualBox Manager. Leave the machine powered off while you set up its hardware.

The MidnightBSD Xfce example shows the existing disk selected. **Finish** is in the lower right corner.

![VirtualBox with the existing MidnightBSD Xfce disk selected and Finish visible](docs/virtualbox/choose-existing-disk.png)

## Configure your virtual machine

1. Select the machine you just created. Click **Settings** and open **Storage**.
2. Look at the **Devices** list. If the disk is under **Controller: IDE** and there is no SATA controller, click **Add controller**, the leftmost icon below the list. Choose **AHCI (SATA)**.
3. Click the **`.vdi`** under **Controller: IDE** and drag it onto **Controller: AHCI**. Leave the empty optical drive on IDE. If the disk is already on the SATA controller, leave it there.
4. Click the disk in its new location. On the right, **Hard Disk** should show **SATA Port 0**.
5. Open **USB**. Check **Enable USB Controller** and select **USB 1.1 (OHCI) Controller**.
6. Open **System → Motherboard**. Choose **USB Tablet** for **Pointing Device** and check **I/O APIC**. For DragonFly BSD, leave **UEFI** unchecked. For the other four editions, check **UEFI**.
7. Open **Display → Screen**. Select **VBoxVGA** for either NextBSD edition or **VMSVGA** for the three Xfce editions. Set **Video Memory** to **128 MB**. VirtualBox may warn that it recommends a different controller for NextBSD. Keep **VBoxVGA** for these two disks. Leave **3D Acceleration** unchecked.
8. Open **Network → Adapter 1**. Check **Enable Network Adapter**. Choose **NAT** in the **Attached to** list and **Intel PRO/1000 MT Desktop (82540EM)** for **Adapter Type**. Check **Virtual Cable Connected**.
9. **Click OK** to save the settings and return to VirtualBox Manager.

Here is the storage setup for MidnightBSD Xfce. The disk is under **Controller: AHCI**, and the field on the right shows **SATA Port 0**.

![The MidnightBSD Xfce disk attached to SATA Port 0](docs/virtualbox/disk-on-sata-port-0.png)

## Start your virtual machine

Select your machine in VirtualBox Manager and **click Start**. A new window shows the system starting up. Wait for the desktop or sign-in screen. Click inside the window before typing.

## Sign in and change your passwords

| Edition | What happens when you start the machine |
| --- | --- |
| MidnightBSD, DragonFly BSD and RedBSD | The system signs you in as `desktop` and opens Xfce. If it asks you to sign in, use `desktop` and the password `OpenSesame`. |
| NextBSD Desktop | NextBSD signs you in automatically as `admin` and opens Workspace. The initial password is blank. |
| NextBSD with Gershwin | Enter `admin` as the username, leave **Password** blank and press **Enter**. Gershwin then opens Workspace. |

The initial passwords are public. Change them on your copy before you let anyone connect to the machine over a network. First, open a terminal.

| Edition | How to open a terminal |
| --- | --- |
| MidnightBSD, DragonFly BSD or RedBSD | Press **Alt+F2**, type `xterm` and press **Enter**. |
| NextBSD Desktop | In the **Workspace** menu, choose **File → New Window**. In the File Viewer sidebar, click **System** under **Domains**. In the list on the right, double-click **Applications**. Double-click **Terminal.app**. Scroll down in the list if you do not see it. |
| NextBSD with Gershwin | Double-click the black **Terminal** icon in the middle of the Dock at the bottom of the screen. |

In the terminal, press **Enter** after each command or password. When you type a password, the terminal shows no characters. The initial keyboard layout is US English.

**NextBSD Desktop and Gershwin.** Type `passwd`. If asked for the current password, press **Enter**. Enter your new password twice. On Gershwin, change your password during this first session. We could open Terminal after a fresh start but could not confirm that the keyboard or mouse worked after [resuming a saved session](#shut-down-your-virtual-machine).

**MidnightBSD, DragonFly BSD and RedBSD** have separate passwords for the desktop account and the administrator. Change both.

1. Type `passwd` to change your own password. If asked for the current password, enter `OpenSesame`. Enter your new password twice.
2. Type `su -` to switch to the administrator account, `root`. Enter the initial administrator password, `CheckOut_TheCrumbs.org`.
3. Type `passwd` again. Enter the new administrator password twice.
4. Type `exit` to return to your everyday account.

## Using your edition

### MidnightBSD with Xfce

Double-click **Home** to open your files in Thunar. Click **Applications** in the upper left corner to find programs and settings. To open a terminal, press **Alt+F2**, type `xterm` and press **Enter**. MidnightBSD uses its own package manager, `mport`, to install software.

[MidnightBSD](https://www.midnightbsd.org/) `4.0.9`. The extracted disk initially occupies **7.35 GB** on your computer. VirtualBox shows a disk capacity of **40.00 GB**. [Release files and verification report](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/virtualbox-2026.12.14-midnightbsd)

![MidnightBSD with Xfce running in VirtualBox](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-midnightbsd/desktop.png)

### NextBSD Desktop

In the **Workspace** menu at the upper left, choose **File → New Window**. In the File Viewer sidebar, click **System** under **Domains**. In the list on the right, double-click **Applications**. Double-click **Terminal.app** to enter commands or **TextEdit.app** to write a document. Scroll down in the list if you do not see them. The Dock runs down the right edge of the screen.

[NextBSD Desktop Preview](https://www.nextbsd.org/desktop.html) `27.0.0`, build `208`. The extracted disk initially occupies **2.76 GB** on your computer. VirtualBox shows a disk capacity of **40.00 GB**. [Release files and verification report](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/virtualbox-2026.12.14-nextbsd)

![NextBSD Desktop running in VirtualBox](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-nextbsd/desktop.png)

### NextBSD with Gershwin

Double-click **System Disk** to browse the disk in Workspace. Double-click the black **Terminal** icon in the middle of the Dock at the bottom of the screen. The menus at the top now belong to Terminal. Click the desktop to bring back the Workspace menus.

[Gershwin Desktop release candidate](https://github.com/gershwin-desktop/gershwin-desktop/releases/tag/nextbsd-rc) for NextBSD, October 20, 2026. The extracted disk initially occupies **7.60 GB** on your computer. VirtualBox shows a disk capacity of **40.00 GB**. [Release files and verification report](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/virtualbox-2026.12.14-gershwin)

![NextBSD with Gershwin running in VirtualBox](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-gershwin/desktop.png)

### DragonFly BSD with Xfce

Double-click **Home** for your own files or **File System** to see how DragonFly organizes the entire disk. To open a terminal, press **Alt+F2**, type `xterm` and press **Enter**. DragonFly uses `pkg` to install software from its DPorts collection.

[DragonFly BSD](https://www.dragonflybsd.org/) `6.4.2`. The extracted disk initially occupies **3.40 GB** on your computer. VirtualBox shows a disk capacity of **40.00 GB**. [Release files and verification report](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/virtualbox-2026.12.14-dragonfly)

![DragonFly BSD with Xfce running in VirtualBox](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-dragonfly/desktop.png)

### RedBSD with Xfce

Open **Applications** in the upper left corner to find your programs. Double-click **Home** to open Thunar. To open a terminal, press **Alt+F2**, type `xterm` and press **Enter**. The red and black background comes from RedBSD. The package manager is FreeBSD’s `pkg`.

[RedBSD](https://www.redbsd.org/) Nightwatch desktop edition. The extracted disk initially occupies **6.38 GB** on your computer. VirtualBox shows a disk capacity of **40.00 GB**. [Release files and verification report](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/virtualbox-2026.12.14-redbsd)

![RedBSD with Xfce running in VirtualBox](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/download/virtualbox-2026.12.14-redbsd/desktop.png)

## Shut down your virtual machine

Save your work before you close the virtual machine window.

| Edition | How to finish your session |
| --- | --- |
| MidnightBSD and RedBSD | Use the terminal instructions below. They let VirtualBox finish turning off the machine. |
| DragonFly BSD | Open **Applications → Log Out** and select **Shut Down**. |
| Both NextBSD editions | Save the running desktop in VirtualBox, as described below. |

On **MidnightBSD** and **RedBSD**, press **Alt+F2**, type `xterm` and press **Enter**. In the terminal, type `su -`, press **Enter**, then enter the administrator password you set. If you have not changed that password, use `CheckOut_TheCrumbs.org`. Nothing appears while you type the password. Press **Enter**. Type the following line and press **Enter**.

```sh
/sbin/sysctl hw.efi.poweroff=0 && /sbin/shutdown -p now
```

The first command selects a power-off method that works in VirtualBox. The setting lasts until you turn off the guest, so use the same line next time. The second command shuts down the operating system.

On **MidnightBSD**, **RedBSD** and **DragonFly BSD**, wait until VirtualBox Manager shows **Powered Off** before you copy the disk or turn off your computer.

**On either NextBSD edition**, the desktop’s **Shut Down** command can leave the virtual machine running. A dark screen or a pause in the console messages does not confirm that the system has finished writing to disk. On Gershwin, the clock kept running after we restored the desktop, but we could not confirm that the mouse or keyboard worked.

To save your NextBSD session, leave the desktop running and close the virtual machine window. In the **Close Virtual Machine** dialog, select **Save the machine state** and click **OK**. Wait until VirtualBox Manager shows **Saved**. You can now turn off your computer. Next time, select the same machine and click **Start** to return to the desktop you left open. Keep both the VirtualBox machine folder and the `.vdi` file. VirtualBox stores the saved memory in the machine folder, separately from the disk.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| VirtualBox cannot open the download. | Extract the `.zip` with all its numbered parts in the same folder. Select the extracted `.vdi` in VirtualBox. |
| VirtualBox reports that it found no bootable medium. | Under **Settings → Storage**, check that the extracted disk is on SATA port 0. Under **System → Motherboard**, turn **UEFI** off for DragonFly BSD and on for the other four editions. |
| Startup appears to have stopped. | In the virtual machine window, open **Machine**. If **Pause** has a check mark, click **Pause** to resume. |
| The screen stays black. | With the machine off, open **Settings → Display → Screen**. Choose **VBoxVGA** for either NextBSD edition or **VMSVGA** for the three Xfce editions. Set video memory to **128 MB** and turn off **3D Acceleration**. |
| The mouse pointer will not leave the window. | Press the Host key shown at the bottom of the window. Check that the machine uses **USB Tablet** and has a USB controller enabled. |
| The network is unavailable. | Under **Settings → Network → Adapter 1**, check **NAT**, **Intel PRO/1000 MT Desktop (82540EM)** and **Virtual Cable Connected**. |
| VirtualBox says a disk with the same identifier already exists. | If the disk is already registered, select it from the list of existing disks. To make an independent copy of a working machine, use **Clone** in VirtualBox Manager. |

## About the Author

Alfredo Llaquet-Alsina is a BSD enthusiast and a writer. His literary work is freely available at [www.TheCrumbs.org](https://www.thecrumbs.org/).

## Nerd Section

The [independent verification record](docs/verification.md) identifies the original disks and records the graphical setup walkthrough and separate download checks.

### How the image is prepared and verified

Three of these five disks look remarkably alike when Xfce appears. By then, each system has already answered a series of questions in its own way. How does the firmware find the operating system? Which filesystem holds your home directory? Who starts the graphical session? What happens to a file you leave in `/tmp`?

| Edition | Firmware | Root filesystem | What starts the desktop |
| --- | --- | --- | --- |
| MidnightBSD | UEFI | UFS | mlogind signs in the desktop account and starts Xfce. |
| NextBSD Desktop | UEFI | UFS | NextBSD’s launchd services bring up WindowServer and Workspace. |
| NextBSD with Gershwin | UEFI | UFS | The Gershwin distribution supplies its own Workspace, Dock and menu bar. |
| DragonFly BSD | BIOS | HAMMER2 | SLiM starts the Xfce session. |
| RedBSD | UEFI | UFS | SDDM selects the installed Xfce session. |

#### From installation media to a writable disk

The [builder](scripts/build.py) records the source URLs and expected SHA-256 checksums for all five installation images. If a mirror supplies different bytes under the familiar filename, the build stops unless another mirror has the expected image. Package repositories can change after the installation image was published. A new installation may therefore contain newer applications than the disk available here.

For four editions, a temporary FreeBSD 15.1 machine does the partitioning. The [installer](guest/install.sh) looks for a second disk with the serial number `OtherBSDTarget` and checks that the first partition does not already exist. The first disk belongs to the helper. Confusing the two would amount to asking the carpenter to saw the workbench in half.

The installer creates a GUID partition table, reserves a small partition for boot code, formats a 128 MiB EFI system partition as FAT32 and gives the rest to the Unix File System (UFS). The firmware can find the loader at `EFI/BOOT/BOOTX64.EFI` on a machine that has never seen this disk before. The loader looks for the root filesystem by its label, `otherbsdroot`. The disk can move from the helper’s second SATA port to the new machine’s first port and keep the same name where the operating system needs it.

After installation, the builder compares the contents of the virtual disk before and after conversion to VirtualBox Disk Image (VDI) format. A comparison of the two files’ checksums would be useless at this point. Their headers and the way they store empty space differ. What matters is that the guest reads the same bytes from the same sectors.

### How MidnightBSD gets its own packages

MidnightBSD supplies its base system and kernel on the installation disc. Its package manager, `mport`, needs a catalog and a collection of packages to install Xfce. A slow connection in the middle of that transaction used to leave a machine waiting for a mirror with very little to say for itself.

The [package preparation script](scripts/midnight_packages.py) retrieves the catalog and checks its SHA-256. The catalog is a SQLite database. A recursive query begins with `midnightbsd-desktop`, `mlogind` and `xterm`. Each package names the packages it needs, which in turn name others. The query follows those relationships until it has the complete set. The script compares each download with the checksum in the catalog and puts the files and index on a temporary DVD.

MidnightBSD then boots in VirtualBox with **4096 MB** of memory and **1 processor**. Its own kernel and package manager perform the installation. An earlier attempt with two processors reached a kernel panic during startup. The [guest script](guest/xfce.sh) also handles a small dependency in the order of operations. It extracts the certificate bundle from the checked `ca_root_nss` package, lets `mport` install that package, verifies the result, and restores the normal symbolic link to the installed bundle.

### Two ways to run NextBSD

The two NextBSD discs each contain a compressed, ready-to-run filesystem called `rootfs.uzip`. The helper mounts that filesystem read-only, copies the directory tree with its permissions and links intact, and changes the boot configuration to use the writable UFS partition. It checks for `launchd` and the window service definitions in `/System/Library/LaunchDaemons`. The installation disc and helper disappear before the desktop test.

[NextBSD Desktop](https://www.nextbsd.org/desktop.html) supplies WindowServer, Workspace and a vertical Dock. [Gershwin](https://github.com/gershwin-desktop/gershwin-desktop) supplies its own applications and a horizontal Dock. Its [global menu](https://github.com/gershwin-desktop/docs/blob/main/user/components/system/menu.md) follows the active application. Each disk starts with the software shipped on its own disc. Switching between these desktops means starting the other virtual machine.

Both images include a display driver for the virtual graphics adapter that identifies itself as `80ee:beef` on the PCI bus. VirtualBox presents that adapter when you choose **VBoxVGA**. The three Xfce editions use **VMSVGA** with different drivers.

### What a second DragonFly boot revealed

The [DragonFly installer](scripts/dragonfly_vbox.py) starts a temporary DragonFly 6.4.2 system from an IDE disk and attaches the original release DVD and a separate SATA disk. The [installation script](guest/dragonfly.sh) checks the serial number before it writes a partition table. Inside the new disk’s first slice it reserves 1 GiB for `/boot`, 2 GiB for swap and the remainder for the HAMMER2 root filesystem. The BIOS starts the loader on the boot filesystem. The kernel then mounts HAMMER2 and finds the rest of the system.

A first version of the desktop could display Xfce perfectly well while ignoring the keyboard. The [Xorg configuration](guest/display.sh) now tells the X server which keyboard and pointer to use. The mouse daemon feeds events to `/dev/sysmouse`, where the X server can read them.

The next version passed a terminal test and failed the second time we started the machine. An old socket in `/tmp` prevented the next X server from opening its own connection. DragonFly now mounts a fresh memory-backed filesystem at `/tmp` on each boot. The test deliberately stores a file in the desktop account’s home directory on HAMMER2. The socket should disappear. Your file should still be there.

### What the RedBSD disk contains

The [installer](guest/install.sh) retrieves the FreeBSD 15.1 base system and kernel and compares them with the entries in the RedBSD installation disc’s manifest. The [branding script](guest/redbrand.sh) copies the loader graphics from that disc and extracts the desktop image from RedBSD’s separately checked theme archive. FreeBSD’s package manager installs Xorg, Xfce, SDDM, the framebuffer driver and the terminals.

The [wallpaper script](guest/red-background.sh) preserves the original Xfce artwork and selects RedBSD’s image for the first workspace. The display can have a different name under the EFI framebuffer and the VirtualBox graphics driver. The script accounts for both. The verifier measures the balance of red, green and blue in the center of the desktop on both boots. This caught an installation that ran Xfce successfully but still showed the familiar blue mouse.

### What VirtualBox actually tests

The [test script](collection/verify.sh) copies the extracted disk to a temporary directory. It records the copy’s SHA-256 before VirtualBox opens it. The [verifier](scripts/verify.py) creates a machine with one disk on SATA port 0, no installation media and the settings in [the edition list](collection/editions.json). It starts each edition twice and records whether the second boot used the same copy or a fresh copy of the original.

- **On the three Xfce desktops**, VirtualBox sends **Alt+F2**, starts `xterm` and types a command. The command checks for a graphical display and a running Xfce panel. On the first boot it creates a file in the home directory and asks the system to write pending changes to disk. On the second boot it looks for that file. Only a successful command turns the terminal purple on the first boot or green on the second. The color gives the verifier a reliable answer even when its text reader misinterprets a bitmap font.
- **On the two NextBSD desktops**, the verifier reads the screen and looks for Workspace and a second recognizable menu or desktop item. A sign-in prompt cannot pass. It then asks VirtualBox to save the running machine, checks for **Saved**, resumes the machine and compares the visible desktop with the screen before the save. The [desktop walkthrough](scripts/workspace.py) also tries the reader’s route to Terminal. The report records whether a shell command ran and whether a file survived a cold restart. Only a successful terminal check supplies a screenshot for the release.

After each desktop check, the [shutdown test](scripts/power.py) asks the guest to turn itself off. On Xfce it opens a terminal, signs in as the administrator and runs `shutdown -p now`. MidnightBSD and RedBSD first set `hw.efi.poweroff=0`. Both powered off on both boots with that setting.

On either NextBSD edition, the test uses the USB Tablet to select **Shut Down** in the desktop menu. If VirtualBox stays on, the tester looks for evidence of a complete halt. For example, it can read the UFS partition’s primary superblock without mounting it. After the guest reports that its services stopped and it requested a kernel halt, a change from mounted to clean confirms that UFS finished its writes. The report distinguishes that result from a guest that powered itself off. If the shutdown remains unverified, the tester discards the disposable copy and uses a fresh one for the next cold boot. The reader’s disk receives none of these keystrokes.

[The December 11 test](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/actions/runs/48848230544) cold-started two copies of each NextBSD edition. All four boots reached Workspace. VirtualBox saved and restored each signed-in desktop. On **NextBSD Desktop**, the tester followed the File Viewer instructions and ran a shell command in **Terminal.app** after each resume. On **Gershwin**, the desktop reappeared with its clock running, but the screen showed no response to the tester’s mouse or keyboard. [An earlier cold start of the same Gershwin disk](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/actions/runs/48845955973/job/150198403384) did open Terminal from the Dock and run a shell command. That earlier check supplied Gershwin’s terminal screenshot. Neither edition demonstrated an automatic power-off in the save-and-resume tests.

### Finding the software on a powered-off disk

On Xfce, the test asks the system’s own package manager for the list of installed names and versions. The runner temporarily forwards a local port to the guest to receive the list, then removes the forwarding rule. The package manager never needs to refresh its catalog or download an update. DragonFly reported 420 installed packages and RedBSD reported 390. On MidnightBSD, reading `/var/db/mport/master.db` from the disk supplied all 488 installed package names and versions.

The [offline inventory](collection/inventory.sh) can also read a UFS disk without starting the operating system. It makes a sparse, raw copy and asks [Sleuth Kit](https://www.sleuthkit.org/sleuthkit/) to locate the partition labeled `otherbsdroot`. The [reader](scripts/read_ufs_inventory.py) walks the allocated directory entries and reads the native package database by its inode, the filesystem’s identifier for that file. None of the guest’s programs run. Nothing mounts or writes to the original VDI.

On NextBSD Desktop build 208, the database at `/private/var/db/pkg/local.sqlite` contains 23 packages. The filesystem also has 29 directories ending in `.app`, including `/System/Applications/Terminal.app`, `/System/Applications/TextEdit.app` and `/System/Library/CoreServices/Workspace.app`. A package can supply several applications. That is why the two counts differ. If an installed list cannot be read, the software record says so and identifies the installation source.

### Checking the copy you downloaded

Each ZIP contains the installed disk, its own `START-HERE.txt` guide, `IMAGE-INFO.txt`, the disk checksum in `SHA256SUMS`, `LICENSE` and `THIRD-PARTY-NOTICES.txt`. The release page also supplies the following files.

| Release file | What you can learn from it |
| --- | --- |
| `SHA256SUMS-downloads.txt` | The SHA-256 checksum of the ZIP file and each numbered part, if any. |
| `PACKAGES.txt` | The installed package names and versions, with the source of the inventory. On the NextBSD editions it also lists the native application bundles found on disk. Any incomplete inventory is identified as such. |
| `verification.txt` | The machine settings, results of both boots and SHA-256 checksum of the disk before the test. |
| `desktop.png` | The desktop as it appeared in VirtualBox. |
| `terminal.png`, when present | A shell command ran in the graphical desktop. The release includes the screenshot only when the check succeeded. |
| `before-login.png`, when present | The sign-in screen the verifier encountered. |

**Check the disk before attaching it to VirtualBox.** Opening the disk can change its header. Starting the guest changes the contents of the disk.

1. Under [Using your edition](#using-your-edition), find your desktop and click **Release files and verification report**. Download `SHA256SUMS-downloads.txt` from the release page into the folder containing the ZIP file.
2. Open a terminal or PowerShell in the download folder. Use the command for your system in the table below to check each part listed in `SHA256SUMS-downloads.txt`.
3. After extraction, open a terminal or PowerShell in the extracted folder. Use the same command to check the `.vdi` against the checksum in `SHA256SUMS`.

| System | How to calculate a file’s SHA-256 checksum |
| --- | --- |
| FreeBSD or OpenBSD | `sha256 filename` |
| Linux | `sha256sum filename` |
| macOS | `shasum -a 256 filename` |
| Windows PowerShell | `Get-FileHash filename -Algorithm SHA256` |

Replace `filename` with the name of the ZIP file, numbered part or extracted disk you’re checking. Compare all 64 hexadecimal digits with the corresponding entry in the checksum list. If a download differs, download the affected part again. If the parts match but the disk differs, extract the ZIP again into a new folder and check the new copy.

On Linux, `sha256sum -c SHA256SUMS-downloads.txt` checks the whole download in one pass. Run `sha256sum -c SHA256SUMS` in the folder containing the extracted disk.

### Maintaining the downloads

The [repackaging workflow](.github/workflows/repackage.yml) starts with the original releases and the checksums in [the edition list](collection/editions.json). It checks every part of the original archive, extracts the disk and records its SHA-256 checksum along with the exact settings used to test it. The [packaging script](collection/package.sh) adds the [edition guide](collection/guide.py) and the other accompanying files. It extracts the disk from the new ZIP to verify that its checksum still matches. A single punctuation change in the guide can change the checksum of the ZIP. It should have no effect on a single byte of the disk.

The [build workflow](.github/workflows/desktops.yml) handles new installations. To request a MidnightBSD build, start the commit message with `[build midnightbsd]` and push the commit to the branch listed in the workflow’s `push` section. For a different edition, substitute `nextbsd`, `gershwin`, `dragonfly` or `redbsd`. Use a comma-separated list without spaces for several editions or `[build all]` for all five. A temporary compressed archive carries the installation from the build job to the test job. GitHub Actions retains that archive for seven days.

| Start the commit message with | What the workflow does |
| --- | --- |
| `[test midnightbsd BUILD_RUN_ID]` | Test the archived installation again. |
| `[repair midnightbsd BUILD_RUN_ID]` | Change the display or input configuration on a copy of an Xfce disk and test the resulting new disk. |
| `[publish midnightbsd BUILD_RUN_ID TEST_RUN_ID]` | Reuse the successful graphical test for that exact installation if only publication needs another attempt. |

Replace `BUILD_RUN_ID` and `TEST_RUN_ID` with the numbers after `/actions/runs/` in the URLs of the build and test runs. A publication retry checks the origin of the test record and matches the tested disk’s checksum with the archive before proceeding. The [publication script](collection/publish.sh) compares each uploaded file’s size and checksum with the local copy.

If GitHub requires a maintainer to create a prerelease tag, prepare a draft prerelease at the build commit. The last argument to `collection/publish.sh` in the [build workflow](.github/workflows/desktops.yml) gives the tag format. Substitute the edition name for `$EDITION` and the build run’s number for `$SOURCE`.

The [December 14 publication checks](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/actions/runs/49207209263) covered all five editions. We copied the tested ZIPs and accompanying files into immutable GitHub releases. GitHub locks the files and tags when we publish each release. We compared the sizes and SHA-256 checksums of all 42 files, then downloaded every public ZIP and checked the extracted disks against [the original disk checksums](collection/original-disks.json).

### License

The project’s original scripts, workflows, configuration and documentation use the [Unlicense](LICENSE). Each operating system and its bundled applications retain their individual licenses. See the [third-party notices](THIRD-PARTY-NOTICES.txt).
