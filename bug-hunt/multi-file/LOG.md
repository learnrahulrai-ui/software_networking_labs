# Log of the hunt for multi-file bugs (from Dec 31, 2026)

What this hunt wants: a bug in an everyday C or C++ program, virtual machines first, that nobody has reported or worked on, that at least 100 ordinary users meet in ordinary use, that does real harm on a normal person's screen, and whose smallest correct repair changes at least 3 files, each for its own reason (a source file and its own header count as one).

Each line below is one idea that was dropped, and the rule that killed it. "Known" means that somebody had already reported or discussed it. "One file" or "two files" means that a repair that small is enough.

**Where it ended (Jan 1, 2027):** the hunt stopped at 20:58 UTC on Dec 31, before its planned end at 02:45 UTC. No idea passed every rule. Seven were exactly the multi-file kind, and all seven had already been reported or repaired by somebody: hidden layers in Xournal++, turned recordings in RetroArch, renamed downloads and "Open Folder" in Transmission, edited profiles in Remmina, renamed parts of a type in Tiled, ignored people in Quassel. The new ones I did find need only one or two files. Most of those were found by reading and not run, and the lines below say which.

- VirtualBox NAT network: change the address range, guests still get old addresses. KNOWN (realtechtalk article), one file.
- VirtualBox NAT network rename leaves machines on the old name: loud error, small harm.
- VirtualBox recording: a copied, renamed or exported machine keeps the old machine's file path. Only when the path was set by hand, one file.
- VirtualBox clone, export, import: 21 random machines compared by VBoxManage. Nothing silent lost (shared folders are left out on purpose; "localhost reachable" of NAT goes back to on after import: one file).
- VirtualBox NAT port rule of a copied machine: the second machine can't take the port, only the log says so. One file.
- 86Box: preferences of several windows overwrite each other. Already solved in the newest source (single settings are saved, others are told to reload).
- 86Box: a cloned machine shares a disk image that lies outside its folder. One file.
- QEMU: guest screen off, window shrinks and the guest wakes up small. Checked in the source: the placeholder keeps the old size.
- QEMU -snapshot with disks added later: written for good. Snapshots are out, and the manual hints at it.
- Audacity 4: tempo change and undo. Known and repaired (issues 7795, 7802, 5849). Its tracker is searched and filled daily by a test team, so most ideas there are known.
- Audacity 4 and time tracks of old projects: known (10261, 10711).
- Kodi, library export and movie versions: known (27607, 24459, 28979). The whole library part is being reworked by many people this month.
- 86Box, Kodi, darktable, QEMU: so many reports and AI repairs per day that an idea there is likely taken before it is checked.
- VirtualBox: a second recording replaces the first one without asking. Known as a wish (forum topic 108777), and one file.
- VirtualBox recording and a changed screen size: known since 2013 (ticket 12396).
- Shotcut: ripple delete moves clips and markers but not subtitles. Known (forum topics 49755 and 51602).
- Shotcut: trim the start of a clip after motion tracking, and the hidden face or box runs ahead of the picture. One function (adjustFilter) can repair it, not tested.
- Shotcut: change the speed of a clip and its keyframes stay at the old times. Known (forum 40347, 36235), and a TODO in the code says so.
- Shotcut: soft subtitles in the export of a marker range. Read: the feed subtracts the start of the range, right.
- RawTherapee: turn a photo by 90 degrees and local edits, spots and gradients stay where they were. Known (3130, 6261, 7426, pull request 7724).
- HandBrake, outside SRT texts are late or early when only some chapters are converted: real (0.5 to 0.8 s off in my test films, more with rare key frames), but the reader and the SRT decoder are enough to repair it, so two files. Killed by the 3 file rule.
- HandBrake, strange first picture with `--align-av`: a black picture put there on purpose. Not a bug.
- VirtualBox, removing a machine that has a linked copy leaves its disks behind: needs snapshots. Banned kind.
- File managers (Nemo, Caja, Nautilus), undo after two folders were merged: the same loss is reported for KDE's Dolphin (499245) and Caja has several undo reports. Known, and close to the banned copy and paste kind.
- VirtualBox, the automatic ("unattended") installation always sets a US keyboard, also on a French or German computer: harm is big, but forum topic 108000 asks for it and the source says "not implemented yet". Known and admitted. Its time zone default has the same fate (a TODO in the interface file).
- VirtualBox File Manager, copied files get today's date and lose their run permission: a real gap (the message list between machine and computer has no "set date"), but it reads as a missing feature and the way from machine to computer is one file. Kept only as a reserve.
- QEMU, second screen with one tablet pointer, screen size and dpi facts, sound volume: limits that are written down or missing features.
- SPICE and virt-viewer: SPICE's bug list can't be read from here, so nothing can be shown to be new.
- cups-filters printing options: 207 change requests in December alone in libcupsfilters. Swarmed.
- HandBrake, picture turned by 90 or 270 degrees with burned-in texts: the texts land in the middle of the picture and run over its right edge (seen in 1.11.2 with a plain film and a plain SRT file; no earlier report found on GitHub or the web). Real, common and new, but two lines in one file (rendersub.c) repair it. Killed by the one file rule.
- HandBrake, marks like "forced", "commentary" or "for the hard of hearing" vanish from sound and text tracks: known (7210, 3961, 4063).
- Strawberry (music player), editing one tag flattens fields with several values: several values per field is known (326), and the tag code was swept by AI contributors in the last two months.
- nomacs (picture viewer), saving an edited picture drops other pages, colour profile or resolution: all known (1439, 1683, 1718).
- Shotcut 26.11.15, a random editor inside the real program (about 200 edits, each one undone and redone): undo of "Remove track" brings the track back without its blending with the lower tracks and shows a hidden track again; redo of a roll edit (Ctrl and drag an edge) leaves a gap. Real, but one or two files each. The rest of the differences can't be seen.
- VirtualBox, about 90 machine options set at random, its service restarted: nothing forgotten. Two richly configured machines opened in the settings window and closed with OK: their files stayed the same to the letter. No bug.
- Fritzing: a random editor in its three linked views, 28 sessions with about 550 edits, each undone, redone, saved and opened again: the three views always agree. Undoing a deletion or a swap forgets that a part was locked, and a capacitor's voltage; an undone trace can come back tied to the other side of the same pad. Each is one file.
- Fritzing: undo doesn't cover every property of a part. Admitted in the source as something still to do.
- Multipass: ticking "bridged" on an existing machine, or cloning one, makes the machine think it is brand new at its next start, so the setup script given at launch runs a second time and files it wrote are put back to their first version. Real, no earlier report found, but it can be fixed in one file (the one that writes the setup disc).
- Multipass: a mount that failed for a missing helper can't be tried again ("already mounted"). One file, error path.
- Multipass: aliases stay behind after a machine is deleted from the window. Already reported (4403).
- Multipass: a machine doesn't start when its natively mounted folder is gone. Already reported (4957).
- Multipass: do bridged clones get the same address from the home router? No, the address is asked for by card number.
- VirtualBox shared folders: random file jobs in a Linux guest end with files of another size or date than in a normal folder. This driver is part of the Linux kernel, whose reports can't be searched, and others already work on VirtualBox's own one (393, 860, 895).
- VirtualBox's screen recorder: films are darker than the screen (white comes out grey). Real, but a number slip in one place. The recorder is being rewritten right now anyway.
- Multipass: quotes around words like "yes" or "1.10" in the setup file given at launch are lost on the way, so they arrive as something else. Two files, and single cases of it were already repaired by others.
- OpenShot: films with non-square dots (DVD, HDV) come out too narrow. Reported in 2018 (1774) and still so.
- Hydrogen: 45 random songs of short tones: every note sounds at the right time, pitch, loudness and side. Early and late notes stop at 45 thousandths of a second at slow tempos: one number in one file.
- SMPlayer: a film has its own subtitle file next to it (loaded by itself) and the person loads another one; after the next restart or reopening the wrong one of the two is shown, because it remembers the number and the numbers swap. By reading. No earlier report found, but one file (core.cpp) can repair it.
- SMPlayer: a phone film that is turned by its own mark, then mirrored by the person, comes back upside down when reopened, because the two steps swap places. By reading. One file.
- Subsurface (dive log): compared what it holds with what its two file formats write. Everything a person can set is written.
- SimpleScreenRecorder: read how picture, sound and pauses are joined. No lost fact found.
- Xournal++: a hidden layer is visible again after reopening. Exactly the kind I want (file writer, reader and names), but reported in 2020 (2492) and somebody proposed the fix on December 27 (8042).
- OpenShot: 18 random films of self-timing clips through its newest core: picture and sound are at the right time, also at half, quarter, four times and backwards speed. Effects look different in the small preview than in the export: already reported (2133).
- RetroArch: films of games that are shown turned are recorded lying on their side. Exactly my kind, but reported in 2017 (4819) and solved. About 180 change requests a month there.
- CherryTree (notes): compared its three file formats; everything a person can set is kept. Its exports are being swept by helpers with AI right now.
- fre:ac (music converter): not in Ubuntu's package list, so not run.
- Xournal++: read copying of pages and layers, printing, the new PDF export, erasing, the dark-screen colours. Only known gaps (hidden layers, 2492) and one-file details.
- Engrampa (archive manager of the MATE desktop): links inside a folder become copies in zip and 7z. Already reported in several forms (48, 254, 558). The option to unpack into a given folder asks anyway: reported (523).
- Engrampa: 24 random renames and deletions through its real window: all right, apart from links.
- Engrampa: open two files of an archive at once, change one, press Update: by reading, the other one is put back and the change is lost. No earlier report found, but one line in one file.
- Transmission: a download whose files you renamed can no longer be fetched from its web address (the engine keeps only the new name, but the web server knows the old one). Reported in 2023 (5968). Rule: somebody reported it.
- VirtualBox: a VMware machine that starts by the modern way (EFI) is brought in as an old-style one and doesn't start. By reading: the reader of the exchange file skips VMware's own line about it. People meet and describe it (ticket 14842), and two files do it.
- aMule (file sharing): its program, service and remote window pass facts by their own protocol, just the shape I look for, and the old bug list is silent. But the project moved to a new home where one person merges about 400 AI-made changes a month. Not run.
- xrdp (reach a Linux desktop from Windows): 23% of its real fixes touch 3 or more files, the best rate I measured. But its shared drives are being swept by helpers this very week (4028, 4031, 4033).
- VirtualBox File Manager with random folders: my test machine is too slow for it (its login gives up after 30 seconds), so it stays unrun.
- Remmina (reach other computers): change a profile while its connection is open, and closing the connection puts the old settings back. Found by reading, but others reported it this very month (3661, 3698, with fixes 2868 and 2869).
- Gerbera (shows home films on the TV): a quarter of its fixes touch 3 or more files, but its import and rename troubles are reported from every side, and Ubuntu's version is a year behind.
- GnuCash (home accounts): its bug list can't be reached from here. Not opened.
- Giada 1.6.1 (loops on stage), its newest release: a reopened song has forgotten which hardware knobs move which effect, and a channel's "play what I recorded" button is off. Real and big, but one file that sees both sides can fix each, the code's own notes point at them, and the version before was right.
- Giada 1.6.1: "Trim" in the sound editor softens the edges instead of cutting. One wrong word. A copied channel forgets its pitch and speed: one line. Names of MIDI channels from songs made before 1.4 vanish: one line.
- Mumble (voice chat): read what the server tells people who join and who change something. Nothing is lost.
- Snapcast (music in several rooms): 30% of its fixes touch 3 or more files, but those are clean-ups, not bugs. Dropped.
- HomeBank (home accounts, in C): its bug list lives on Launchpad, which can't be reached from here. Not opened.
- Tiled (game maps): rename a part of a self-made type, and every object loses its value. Exactly my kind (many files), but reported in 2023 and 2024 (3682, 4011).
- Money Manager EX: saved reports remember accounts, payees and categories by name, so a rename empties them. No earlier report in 9 searches, but one file that writes and reads them could keep numbers instead, as it already does for tags.
- Qtractor: rename a sound channel, do tracks and sends still find it. Read: it updates all of them.
- HandBrake 1.12's new sound filters, one of which changes the number of speakers. Read: every encoder asks for the new number.
- Cockatrice (card games online): what does a player who joins late or comes back not get told. Nearly all is passed on, and a bot plus the makers repaired exactly this area from August to December 2026.
- Transmission, Windows and Qt window: "Open Folder" looks in the wrong place while a download sits in the folder for unfinished ones. My kind (the engine knows, the window is never told, 5 files), but a sister program by the same author repaired exactly this on December 3, 2026.
- PokerTH (online poker): bots and the makers repair the messages between server and players every week.
- LibreOffice: a setting lost between saving and opening would touch 3 or more files, but its bug list turns my reader away and its rules of November 24, 2026 forbid bug reports written with AI.
- mpc-qt (video player): switch shuffle on and off and your own order of the playlist is gone. New by its complete bug list, but one file fixes it (read, not run).
- Quassel (group chat with a core that stays online): messages of ignored people light up a chat again after a restart. Exactly my kind (database, core and windows), but reported in 2018 and repaired in 0.14. Everything else you see live is stored whole (read).
- KiCad 10, circuit board part: about 1,000 settings set one by one through its own Python, saved, opened again, compared. Lost: the lock on a point, on an alignment target and on a footprint's text. New small bugs, writer and reader only (2 files).
- KiCad 10: a sheet that is left out by default but fitted in one design variant stays left out for that variant on the board. Known: reported on March 9, 2026 (23377).
- KiCad 10: the board editor's own parts list ignores the chosen variant. One file, and a report from December covers the board editor's outputs in general (26197).
- KiCad 10: what you change in a variant on the board never travels back to the drawing. By reading. Two files (the part between them already carries it).
- KiCad 10, design variants in general: 109 reports mention them, 98 of them from 2026, and the makers repair them every week, so new ideas there are mostly taken.

Linux kernel 7.4 (January 1, 2027, by reading only, nothing run):
- Went through the titles of all 3,737 core changes of 7.4 and of 8,528 from the year before, and read those that change what an old fact means. One idea holds so far and waits for its test.
- A virtual machine that gets more memory while it runs keeps the limits it had at start. Real, but described by others in September and October 2026.
- A file in a shared folder, copied while another program is still writing it, can come out as zeros (the kernel asks the file server where the data is before handing over the newest data). Real, but described on November 20, 2026 (fuse-backend-rs 361).
- Windows disks (both drivers) and exFAT drives: the same question is answered right.
- New order of waking up sleeping programs: a reader can swallow a wake-up meant for a neighbour. Only in the unreleased 7.5, so out.
- Big memory requests now give up sooner: a few USB sound and TV devices have no second try. Few users, goes away on retry, one line.
- Pipes wake fewer waiters since 7.3: one way of sharing a pipe between workers loses a wake-up, but no common program shares pipes that way.
- Old-style filtering on container bridges is off inside unprivileged containers since 7.4, which breaks some Kubernetes set-ups. Done on purpose and documented.
- File closing at program end, network "send buffer is full" marks, big pages, coming and going of network devices: read, all handled by their authors.
- A host that switches programs the new quiet way often skips the note that tells a guest "this processor is paused". Real by reading, but it only costs speed.

Linux kernel 7.4, second pass for things you see on a laptop (January 1, 2027, by reading only):
- Graphics memory that could be given back is not counted as available memory. Real, but others describe it since November 2026 (earlyoom 407 and more).
- Network TV over Wi-Fi: after a laptop moves to another access point, IPv4 streams can stop for about two minutes, because only IPv6 announces its groups again. Real by reading, but clock-sync users met the same gap in 2022.
- Merged broadband (PPPoE) packets, new in 7.2: a machine that only passes them on may send them out uncut. Real by reading, but it needs a rare set-up.
- New order of IPv6 addresses on a network card: could keep a dead address in use after the provider changes it. Fixed: taken back in 7.1.
- A virtual machine's network queue now waits when it is full instead of dropping: taken back in July 2026, now only on request.
- New fair sharing of the graphics card: waiting time is not billed by mistake, and it is no longer the default.
- "sync" reaching file system programs: only those that ask for it.
- Game controller rumble set up earlier, caps lock lights, bridge address table, network file times with memory writes: read, all handled.
- A USB stick pulled out during a copy: only the FAT driver doesn't tell programs. One driver, a missing feature.
- A virtual machine is not told that the host's cable was pulled: known since 2012.

Linux kernel 7.4, third pass: where two teams' beliefs meet (January 1, 2027, by reading):
- A network folder (NFS) hangs after a laptop moves from cable to Wi-Fi. Real, reported since 2007.
- A Bluetooth keyboard can repeat a letter after its link drops, because the Bluetooth program keeps the keyboard alive. Reported in 2016 (Launchpad 1550050).
- OpenVPN's program and its kernel part each leave it to the other to keep packets small enough, so full packets are cut in two. Real, but written about in 2026 (osso.nl, vyos 5515).
- OpenVPN's kernel part ignores "bind to this card" (--bind-dev). Reported (issue 683).
- Sandboxes kept USB drives busy after they ended. Found, taken back and redone by the authors themselves (7.3, 7.4).
- 7.4 closes a program's "close on start" files before the new program is in place: only a split-second gap.
- Fewer wake-ups on pipes, delete notices, idle time with a busy host, kernel threads without a root folder: all handled by their authors.
- Spare graphics memory is not counted as available memory: one line fixes it, and others describe it.
- The kernel's crypto service is now restricted by default: the Wi-Fi and Bluetooth programs that need it are on the list.
- The new layout of the interrupt table: irqbalance reads it right.
- Kernel parts that act on the "root group" although every desktop program now has its own group: read, no wrong result found.
- Wi-Fi 7 with several links at once: old status files stay empty on purpose.
- Windows shares: folder lists kept on the client are refreshed after its own changes. Right.
- One computer with two differently set mounts of the same NFS export: its own change through one mount is not told to the other. Real by reading, but the manual warns about separate caches.
- Tunnel packets sent from a guest through the host's address translation: the outer checksum may come out wrong when only the inner one is left to the card. By reading, server set-ups only.
- Giada's lost settings (see above): a TODO in its own code names both, so they are admitted.

Fourth pass: gaps between programs, deep bugs only (January 1, 2027, by reading):
- Nextcloud's desktop program: 377 change requests in December alone, most of them with AI. Not opened further.
- New driver for Windows disks in Linux 7.1 and the program that mounts USB drives: the options fit.
- systemd 263 cuts programs in other network rooms off from virtual machines (vsock). On purpose, and spelled out in its release notes.
- systemd 263 sorts desktop programs into folders by name: programs that read only one level may lose them. Shallow.
- New way to watch for mounted drives (fanotify in util-linux): no desktop program uses it yet.
- A laptop that shares its VPN by hotspot throws the answers away (NetworkManager since autumn 2025 switches forwarding on card by card and skips tunnels made by other programs). Real by reading, but its makers fixed the same gap for mobile modems in July 2026.

## Fifth pass: where files, memory and container limits meet, and the neighbours (read only)

- Container that writes a big file to a network drive is killed while its memory is only that file: real, named by others in Oct and Dec 2026 (eve 6756, kubevirt 20240). Dropped.
- Raspberry Pi OS, first setup against the desktop's own Wi-Fi profiles: same kind of mix-up, already found by its users and makers (trixie-feedback 40, 77, 99). Dropped.
- Flatpak document portal and device numbers that change at each start: solved on both sides.
- QEMU volume remembered by program name: needs two machines and a rate change. Dropped.
- NetworkManager hands packet forwarding back after a hotspot: reads the live default, sound.
- virt-manager leaves the base disk after deleting a machine with snapshots: reported (810). Dropped.
- Names made by hashing other facts in 20 system programs: nothing new.
- Linux Mint's own 36 programs: eight months of changes by title, two programs in full. Nothing deep.
- Windows' Linux (WSL 3.1.0): the old part is well swept by its users, the new container part is careful.
- Pi-hole's engine: a device has several names, and the makers already check again when one changes.
- Ubuntu's own changes to other people's programs: about 45 of the 260 bigger ones read. Nothing deep.
- libvirt names a machine's firmware file after the machine; a rename leaves it behind. Real, but virt-manager already works round it in its own rename.
- VirtualBox: the firmware file of a copied, moved, renamed or deleted machine is handled by hand, and right.
- The daily cleaner of the shared temporary folder and a running desktop's X lock: real, reported in 2024 (systemd 35182), and the newest code keeps the locks.
- virt-manager: saved and running settings are kept apart on purpose.
- PackageKit, prepared updates that no longer match at the restart: reported (1041, 1046, 1057) and being reworked by its maintainer.
- Home Assistant's supervisor: its list gets daily reports with the exact cause worked out.
- PrismLauncher: refuses anything made with the help of AI, reports included. Not opened further.

## Sixth pass: less swept programs that steer other programs (read only)

- Rest of the files, memory and container limits area: read. One more mismatch, when a disk image file (loop device) is in between: the container pays for the cached file, a kernel worker writes it out, so nobody slows the writer. Few ordinary people have that.
- NetworkManager-l2tp: two such VPNs at once and the second ends the first. Plain, and rare.
- linux-wifi-hotspot: switching the hotspot off also switches forwarding off for machines started in between. Real, one line fixes it.
- An app from Flathub that gets a new name no longer finds its saved passwords (four projects). Real and deep, but one app's maker wrote the same loss down in November 2026.
- quickemu, Waydroid, sddm, WinApps, qemus/qemu: nothing deep. distrobox is Go now.
- dockur/windows: an install that never ended nicely is deleted at the next start. Real, reported in September 2026 (omarchy 11603, winboat 880).
- A copied Windows 11 machine without its security chip's memory: asked about in 2021 and 2024.
- Multipass and the computer's own network profile for a bridge: reported in 2022 (2537, 2543).
- virtio-win's shared folders: Explorer's read-only mark on a folder becomes "nobody may write" on the Linux side. Real, one condition fixes it.
- Shared folders of VirtualBox in the Linux kernel: a file replaced by an older one may go on showing the old content. Real by reading, one character fixes it.
- Pi-hole: groups of a device that got another device's address: reported (FTL 2912).
- VirtualBox on top of KVM: swept in November 2026 (1012, 1016 to 1019).
- DKMS, firewalld, ZeroTier, sane-airscan, input-remapper: nothing deep. firewalld and NetworkManager leave a VPN's card out when the firewall reloads: real, few people give a VPN its own zone.
- cups-browsed: about 45 repairs in December 2026 alone. Not opened further.
- OBS: rename a microphone and the ducking that listens to it is silently off after the next start. Real by reading, easy to fix.
- EasyEffects files a preset under the translated name of a socket. Real, rare, one word. Its makers and users sweep that function.
- AppImageLauncher: an updated app loses its place in the dock: reported in 2020 and 2021.
- "White lies" between programs (make it think, pretend, trick): about 1,450 places in 150 programs and in the kernel parts ordinary people use. Nothing like the one in Multipass.

## Seventh pass: translators, "already done" marks and distributions' own glue (read only)

- A virtual machine's start program (EDK2 with QEMU's order): starting once from a rescue CD can drop the entry of the installed system. Real, talked about by its makers in 2016.
- Every Flathub app gets the same file date (1970), so programs that go by dates keep something old after an update: real in Wine and Qt, others wrote about both.
- Fedora 45 on a network without old-style addresses: a VPN goes silent after "connected". Real, told to OpenVPN on November 27, 2026.
- The same made-up address on every such laptop: it is not handed to others, the translator swallows those messages.
- Time zone names Kolkata and Calcutta: programs that send the name the other side doesn't know are hours off. Met by many web servers in autumn 2026.
- KDE's settings steps never run on Fedora's image systems (all files have one date): real and wide, the same cause was written down by somebody else on December 6, 2026.
- "Recent files" of a Flathub app on a USB stick or network drive: reported in May 2024.
- "Open with" goes on with an old default: reported in July 2026.
- Linux Mint 27 clears out old kernels: its window says so, and somebody is repairing that spot.
- Two backup plans on one store in Vorta: asked about in January 2023.
- Firefox's moved folder: only in rare cases. Ubuntu's settings mover: running a step twice does almost no harm.
- TuneD, Pop!_OS, Proton VPN, PIA, RetroDECK, dnf5, Raspberry Pi desktop, Mint's file manager: nothing deep.
- Swept by others, not read further: Qubes, xrdp, OpenWrt, RetroArch, Pi-hole, Bottles, KDE's newest system programs, VirtualBox since December 24, 2026.
- No AI help wanted there, so not read: SDL, Proton, LXQt; LibreOffice asks for permission first.
- 1,681 comments about what another program does or never does: none is wrong with a real effect.

## Eighth pass: the kernel and QEMU where a newcomer gets a fast answer (read only, January 2, 2027)

- One machine inside another, both hand out number 3 for the direct line (vsock): refused since 2019.
- Scheduler's single queue (7.3) and the timer rework (7.1): show only as faster or slower.
- VLANs that follow their card a moment later (7.2), neighbour tables per container, the bridge's memory of VLANs, kernel threads without a file tree, covers over unmounted folders, the remembered payer in container groups: every case is handled.
- Changes that needed repairs far away from themselves since September 2025: only four, nothing left over.
- KVM, vhost, tun, tap, Bluetooth core, TCP/IP send and receive, sched_ext, overlayfs, Windows file sharing client: several people with AI go through them every week.
- Changes that newly say no, January to December 2026 (about 1,260 titles, 17 in full): messages to a paused virtual machine were thrown away since 7.2, and its makers repaired that in September 2026. The others are on purpose.
- Linux 7.4 changes that remember, reuse or skip something (564 titles): nothing for ordinary people.
- Old and new music messages: knobs with certain controller numbers never reach programs that open the device the new way. Real, one program's maker wrote the cause down. PipeWire has the new way off.
- Big DSL packets since 7.2: only a machine that bridges them on could send one a card can't split.
- New NTFS driver and a hibernated Windows: goes read-only, as it should.
- QEMU's network padding, tap, input, sound, clock, console: nothing for ordinary people.
