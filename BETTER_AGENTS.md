In this file, the assistant must maintain the change history, record the decisions made, keep an up-to-date map of all repository files explaining their purpose, explain the directives to be followed, and document how new decisions translate into new or updated directives and files. This documentation file can grow as much as convenience requires.

# Maintaining OtherBSD desktops for VirtualBox

Keep the one-sentence instruction in `AGENTS.md` and this opening paragraph verbatim. Record each change here and update the file map in the same commit. The public holding page lives on `main`. Build, test, and document the editions on `development`. Commit the documentation and recipes here. Publish large VM disks as development prerelease assets.

## Image and documentation decisions

- Use the named upstream system and desktop for each edition. Record the exact media used, digest, hardware settings, and sign-in procedure. Credit each upstream project and retain its installed licenses.
- Keep the desktop disk writable. An installer, a text login, and a picture of a login window each prove different things. Link a desktop download after checking the installed session on VirtualBox with the ISO disconnected.
- Keep ordinary setup above the README’s Nerd Section. Include actual screenshots, download sizes, checksums, and limitations as the evidence becomes available.
- Build commands can create or format only the fresh guest disks allocated by the workflow. Test a disposable copy. The release archive keeps the bytes that were verified.

## Repository map

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Direct editors to this maintenance record. |
| `BETTER_AGENTS.md` | Track decisions, their implementation, the file map, and change history. |
| `README.md` | Edition index, VirtualBox setup, sign-in, and build information. |
| `LICENSE` | The Unlicense for original project work. |
| `THIRD-PARTY-NOTICES.txt` | Identify the systems and desktop software distributed under their own terms. |
| `.github/workflows/desktops.yml` | Select, build, archive, test, and publish requested development editions. |
| `scripts/build.py` | Fetch verified inputs, start a disposable build VM, and compare the exported VDI with the source disk. |
| `scripts/host.sh`, `scripts/vbox-host.sh` | Prepare the Linux build runner and install the checksum-pinned VirtualBox verifier. |
| `guest/install.sh` | Install NextBSD, Gershwin, MidnightBSD, or the RedBSD desktop from its distribution medium onto the second disk of a FreeBSD helper. |
| `scripts/midnight_packages.py` | Read the official mport index, fetch the desktop dependency set by SHA-256, assemble a package DVD, and provision the native disk on single-CPU VirtualBox EFI. |
| `scripts/dragonfly_vbox.py` | Boot a temporary DragonFly helper from IDE, mount the pristine distribution DVD, and install a separate SATA target. Record the guest screen and serial output. |
| `guest/dragonfly.sh`, `guest/dragonfly-target.sh`, `guest/dragonfly-repair.sh` | Identify the non-helper disk, install DragonFly and native DPorts on a blank target, or mount an existing HAMMER2 copy to update its desktop input drivers. |
| `guest/display.sh`, `guest/repair.sh` | Bind the EFI framebuffer or BIOS VESA driver to VirtualBox’s PCI graphics slot and apply this setting to a newly converted, identity-checked archived disk. |
| `guest/redbrand.sh`, `guest/red-background.sh` | Install RedBSD’s upstream loader graphics and use its wallpaper as the Xfce package’s default background. |
| `guest/xfce.sh` | Configure the everyday and administrator accounts and the installed Xfce session. |
| `scripts/verify.py` | Boot an extracted disk under VirtualBox, exercise its graphical session, and capture evidence. |
| `scripts/archive.sh`, `scripts/publish.sh` | Compress the checked disk, verify the extracted bytes, and publish measured release assets. |

## Change history

- **November 30, 2026.** Created the public repository with the Unlicense and “Coming soon.” on main and in About. Branched development from the holding page. Modeled the desktop disk collection on the companion OpenBSD and FreeBSD projects. Added pinned upstream sources, guest installers, split-archive handling, and a VirtualBox test before publication.
- **EFI and first-boot configuration.** The first install reached the EFI partition and the default FAT32 cluster size was too large. Set one sector per cluster in `guest/install.sh`. Use MidnightBSD’s own desktop metapackage, mlogind, and first-boot completion receipt. Both NextBSD media carry a VBoxGraphics driver for PCI 80ee:beef, so `scripts/verify.py` selects VBoxVGA for those guests.
- **DragonFly live startup and screenshots.** Start the installer through the live system’s rc.local hook. Attach the original upstream DVD separately for copying, use the writable live /tmp for mount points, and send the installer trace to the serial log. Capture the guest screen during installation for troubleshooting. Save the Xfce release screenshot after the running desktop has passed the terminal check.
- **VirtualBox setup and sign-in.** Added the extraction, disk attachment, per-edition hardware, accounts, checksums, and troubleshooting to README. Run the native NextBSD desktop check as soon as its archive is available while the other guests install.
- **MidnightBSD package provisioning.** Boot this target with the same EFI firmware type as its distributed VM. Keep a temporary serial console while installing its desktop, restore its normal loader configuration before export, and retain the QEMU framebuffer in installation diagnostics.
- **Publishing a verified disk.** Native NextBSD reached its signed-in Workspace on both disk-only VirtualBox boots. Set the GitHub CLI repository explicitly because the upload runs in the extracted archive directory, and use a stable per-build tag that can recover a draft or recognize an identical published disk.
- **DragonFly installation hardware.** The legacy optical loader spent many minutes at its countdown on QEMU’s software-emulated AHCI controller. Use the already exercised VirtualBox host, its PIIX4 IDE controller for the two DVDs, and a separate 40 GiB SATA disk. Compare the native VDI with its intermediate and exported formats.
- **Release recovery.** GitHub restricts the workflow token from creating development tags with workflow changes relative to main. The owner-authorized release page can prepare drafts on the exact build commit. A publication retry can reuse a completed GUI check. The workflow confirms its branch, workflow, selected disk, successful GUI step, screenshot, and record before uploading the checked archives. Added desktop-specific navigation and credits to README.
- **Disk identity in the test record.** Record the original VDI file size and the digest from its checked archive before opening the disposable copy. The RedBSD desktop archive finished building and can enter the disk-only Xfce check immediately.
- **Native MidnightBSD packages and published NextBSD disks.** The MidnightBSD installer reached its mirror but stalled after downloading the index. Prepare an authenticated local package DVD from the official index, and run provisioning synchronously before the first console login. Linked the two public NextBSD archives, their verified sizes, screenshots, and records in README.
- **Xfce boot detection and package mirrors.** Some EFI boot text has enough color to resemble a graphical screen. Wait for the graphical display before sending the Xfce launcher shortcut, and preserve Xorg diagnostics on a failed disposable test. Verified MidnightBSD’s discovery and main distribution mirrors against the package index.
- **DragonFly helper and upstream payload.** Both optical boot tests stayed in the legacy loader. Boot a checksum-pinned 6.4.2 helper from a separate IDE hard disk. Use its local console, mount the pristine official release DVD for the target files, and match the new SATA target by its serial number before partitioning. Discard the entire helper after installation.
- **RedBSD EFI graphics.** The boot log showed that RedBSD’s upstream fragment requested a missing Lua graphics definition. Adapt the installed FreeBSD loader definition to display RedBSD’s own PNG. Explicitly select the scfb Xorg driver for the EFI display, matching the known framebuffer approach in the companion project.
- **DragonFly helper identity.** Its kernel identified both DVDs and reached HAMMER2. The boot configuration expects the helper’s original IDE serial QM00001. Reproduce that serial only for the disposable IDE disk. The separately identified SATA target and the final portable root use their own configuration.
- **Match the user’s VirtualBox console.** The RedBSD diagnostic boot selected the serial port as its primary console. Use the ordinary VirtualBox hardware profile with no serial port for the desktop check. Read diagnostic commands on the VM’s own screen and handle a graphical sign-in with the documented local account if it appears.
- **MidnightBSD trust store.** The native package manager stopped on the CA bundle’s symbolic-link sample file. Initialize the standard link and its real certificate bundle from the hash-verified upstream ca_root_nss package before mport processes the desktop dependencies.
- **Reproduction and source attribution.** Documented the build, test, and publication-retry inputs. An automated draft uses the disk build’s own commit as its target, and publication supplies links to both the source build and the actual VirtualBox test.
- **Exact Xorg binding and disk repair.** The RedBSD display-manager log identified the correct Xfce session, and Xorg requested an explicit framebuffer bus ID. The common EFI graphics file now identifies PCI 0:2:0 and the matching Screen section. A repair run checks an existing archive, copies its VDI, applies this change, and repeats export, archive, and graphical verification.
- **Keep installation independent of screen reading.** DragonFly formatted the target, copied its official release, and was extracting Xfce dependencies when an optional OCR call timed out. Stop reading the helper’s screen as soon as the installer starts and follow the serial transaction thereafter. Select the installed VESA driver and VirtualBox PCI slot for DragonFly’s BIOS display.
- **RedBSD wallpaper and graphical evidence.** An installed Xfce terminal passed both boots, but the screenshot still showed the stock Xfce mouse. Set the default image used by the installed Xfce binary, keep the original wallpaper selectable, and require the RedBSD color signature in screenshots on both boots.
- **Native trust-bundle ownership.** MidnightBSD rejected an archive-owned file seeded before its package took ownership. Initialize only the local sample destination, install ca_root_nss first through mport, compare both certificate files, and then use the package-managed bundle for future updates.
- **Xfce background defaults.** The FreeBSD port builds xfdesktop 4.20 with the upstream xfce-x.svg default. Apply the official RedBSD image at that path, preserve the original, and initialize the desktop account’s Xfconf settings for VirtualBox display names.
- **MidnightBSD native provisioning hardware.** The kernel panicked in GEOM immediately after starting the second emulated CPU, before running mport. Provision on the same one-CPU VirtualBox EFI profile as the distributed disk, with a serial build log and the verified package DVD. Compare the disk before and after format conversion.
- **Published RedBSD desktop edition.** Linked build 46492262038 in the download table. The archive contains the installed 40 GiB UFS desktop disk. Two disk-only boots displayed the upstream RedBSD wallpaper and ran an Xfce terminal; the second boot found the file saved on the first. The release includes the actual screenshot, boot record, and checksums.
- **DragonFly desktop input.** The installed HAMMER2 disk opened Xfce in VirtualBox. Its X server had only the legacy keyboard and mouse drivers. Install the two input drivers recommended by the DragonFly handbook. The native helper can mount a checked copy of this disk and install the missing drivers without repeating the complete distribution installation.
