# Log of the hunt for multi-file bugs (from Dec 31, 2026)

What this hunt wants: a bug in an everyday C or C++ program, virtual machines first, that nobody has reported or worked on, that at least 100 ordinary users meet in ordinary use, that does real harm on a normal person's screen, and whose smallest correct repair changes at least 3 files, each for its own reason (a source file and its own header count as one).

Each line below is one idea that was dropped, and the rule that killed it. "Known" means that somebody had already reported or discussed it. "One file" or "two files" means that a repair that small is enough.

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
