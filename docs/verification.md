# Independent checks of the Other BSD downloads

These checks took place on December 11, 2026. The setup walkthrough used Oracle VirtualBox 7.2.22 r175245 on Debian 13 for x86-64. The test computer ran Debian kernel 6.12.117 in QEMU using software emulation. Xvfb provided an X11 display for the English VirtualBox Manager.

For each edition marked **Passed** under **Settings walkthrough**, the reviewer created a new machine in the graphical interface, chose an existing test disk, clicked **Finish**, and moved the disk from IDE to SATA port 0. After the reviewer clicked **OK**, VirtualBox reported the expected operating system profile, base memory, processor count, firmware, USB tablet, USB controller, graphics controller, video memory, 3D setting, and network adapter. Each machine remained powered off. The walkthrough used empty example disks. The separate desktop tests start copies of the installed systems.

The original SHA-256 values come from the editions that readers could download before the packaging changes. A value in the final column means the reviewer independently downloaded every part of the new public ZIP without signing in, checked every part against the published checksums, and calculated the SHA-256 of the extracted virtual disk. The ZIP also contained the five accompanying files. The instructions and disk information inside the ZIP matched the copies on its release page. If a row says only “Package contents checked,” the public archive lists the correct files and original disk checksum. The complete download has not yet been independently verified.

| Edition | Original VDI SHA-256 | Settings walkthrough | VDI SHA-256 from the new public ZIP |
| --- | --- | --- | --- |
| MidnightBSD 4.0.9 with Xfce | [`f473f85d1d5fb3c990e3cca062d0e172edbf312374ca79186ca9e32df7bb1f22`](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/development-midnightbsd-46502614088) | Passed | Pending |
| NextBSD 27.0.0 Desktop Preview | [`06d8abede4b51da25cb0ca6342070ebeca097230dd98f71705dae2e7eca66901`](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/development-nextbsd-46478517220) | Pending | Pending |
| NextBSD with Gershwin Desktop | [`c9a0485b129c0d14f672050f24103cdd574cb1d32a80d8a8bf906fce6d9cad43`](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/development-gershwin-46478517220) | Pending | Pending |
| DragonFly BSD 6.4.2 with Xfce | [`24fc88afb79d7bbc418a8e351767394e7ba81ba9a59864ce8d3bd8e3bfe089f6`](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/development-dragonfly-46503348479) | Pending | Package contents checked |
| RedBSD Nightwatch with Xfce | [`7c553b230c0e5d70f3aa81b5dedb564086e3d8185a4b059b04861dfbb12c68d3`](https://github.com/AlfredoLlaquet/OtherBSD-VM-for-VirtualBox/releases/tag/development-redbsd-46492262038) | Pending | Pending |
