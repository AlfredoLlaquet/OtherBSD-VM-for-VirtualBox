# Other BSD desktops for VirtualBox

This project prepares installed amd64 virtual disks for five desktop editions. A disk appears in the download table after it boots from its own storage and opens its desktop in VirtualBox. The first builds are in progress.

Created and directed by **Alfredo Llaquet-Alsina**. Implemented by **ChatGPT**.

[OpenBSD 8 desktops](https://github.com/AlfredoLlaquet/OpenBSD8-VM-for-VirtualBox) · [FreeBSD 15 desktops](https://github.com/AlfredoLlaquet/FreeBSD15-VM-for-VirtualBox)

| Edition | Desktop | Source |
| --- | --- | --- |
| MidnightBSD 4.0.9 | Xfce | [MidnightBSD](https://www.midnightbsd.org/) |
| NextBSD 27.0.0 build 208 | NextBSD Desktop Preview with Workspace and the Dock | [NextBSD](https://www.nextbsd.org/desktop.html) |
| NextBSD with Gershwin | Gershwin Desktop RC, October 20, 2026 | [Gershwin](https://github.com/gershwin-desktop/gershwin-desktop/releases/tag/nextbsd-rc) |
| DragonFly BSD 6.4.2 | Xfce | [DragonFly BSD](https://www.dragonflybsd.org/) |
| RedBSD Nightwatch | Xfce with the project's boot graphics and desktop background | [RedBSD](https://www.redbsd.org/) |

## Nerd Section

The recipes pin each installer by SHA-256, produce a separate writable disk, and compare the exported VDI with the installed disk sector for sector. The VirtualBox check uses the extracted archive and a fresh VM with its optical drive empty. See the [build workflow](.github/workflows/desktops.yml) and [original and third-party licenses](THIRD-PARTY-NOTICES.txt).
