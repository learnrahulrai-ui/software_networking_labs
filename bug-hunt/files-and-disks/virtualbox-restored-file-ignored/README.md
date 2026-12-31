# VirtualBox shared folder: you put an older version of a file back, and the Linux guest keeps the newer one

**Status:** the kernel's own driver (`fs/vboxsf`) on Linux f69035c81d7 (Dec 29, 2026) reads the wrong text every time.
**Not tested with VirtualBox itself.** I have none here. The real driver ran against a stand-in for the host that I wrote (`fakehost.c`).
Ubuntu's driver files for 6.17.0-42 and 7.0.0-56 contain the same comparison (read from the machine code, not run).
A trial fix (one comparison) gives 0 wrong.

**Harm:** you share a project folder with a Linux guest. The guest has read a file. On the host you bring yesterday's version back.

| On the host | In the guest |
|---|---|
| `cp -p app.conf.bak app.conf`, `mv`, `rsync -a`, `tar x` | the guest still reads **the version you threw away** |
| the old version is longer | the newer text, and **zero bytes behind it** |
| the old version is shorter | the newer text, cut off |

It stays so. After 7 minutes and six more reads: still the wrong text. `ls -l` in the guest shows the right date and the right size.

**And it comes back to the host:** a guest program that reads the file, changes one setting and saves it writes the thrown-away version over the restored one.
On the host none of the restored lines was left.

**Class:** two owners (4 of 5). Each side has its own copy of the text. A date is all that they exchange, and they read it differently.

**Setup:** Linux 5.6 or newer in a VirtualBox guest, shared folder mounted with the kernel's own `vboxsf`. Ubuntu ships it as a module.
Whoever installs the "Guest Additions" from VirtualBox's own CD gets another driver, which I did not look at.

**Earlier reports:** none found for this cause. 7 searches, 3 pages. VirtualBox ticket 14424 (2015, still open) reads alike: old text, zeros behind it,
cut to the new size. It is from before this driver existed (2020), and nobody there names an older date as the cause for sure, one comment guesses at the date.
VirtualBox's forum refused one page, Mageia's bug 26214 wanted a browser check, lore.kernel.org is refused. Not sent.

## The two beliefs

| Who | believes |
|---|---|
| `vboxsf_inode_revalidate()`, since the driver came in (0fd169576648, February 2020, Linux 5.6) | "A changed file has a **later** date. Not later: my text is still good" |
| `cp -p`, `mv`, `rsync -a`, `tar x`, and copying in the Windows Explorer | "A copy keeps the date of the original" |

The line:

    if (timespec64_compare(&mtime, &prev_mtime) > 0)
            invalidate_inode_pages2(inode->i_mapping);

The SMB and FUSE clients in the same kernel ask "is it **another** date?", NFS has a change number. I tested Samba, ksmbd and NFS with `cp -p`, `mv` and `rsync -a`: right 36 of 36 times.

## Every value, step by step

`app.conf`, 50 lines. Date as day and time.

| Step | What happens | host: text, date | guest's memory: text | date the guest knows |
|---|---|---|---|---|
| 1 | host saves the new version | new, Dec 31 09:40 | | |
| 2 | guest reads it | new, Dec 31 09:40 | new | Dec 31 09:40 |
| 3 | host: `mv app.conf.bak app.conf` | **old, Dec 30 09:40** | new | Dec 31 09:40 |
| 4 | guest opens the file and asks for the date | old, Dec 30 09:40 | new | **Dec 30 09:40** |
| 5 | the guest compares: is Dec 30 later than Dec 31? No. It keeps its text | old | **new** | Dec 30 09:40 |
| 6 | next open: is Dec 30 later than Dec 30? No | old | **new** | Dec 30 09:40 |

**The hard step is 4.** The guest takes over the older date. From then on both dates are equal, so nothing can tell the guest any more that its text is wrong.

## Result

`older.py`, 3 rounds each:

| What the host does | driver as it is | trial fix |
|---|---|---|
| edits the file in place (date: now) | 0 wrong | 0 |
| `cp backup file` (date: now) | 0 wrong | 0 |
| `cp -p backup file` | **3 of 3 the thrown-away version** | 0 |
| `cp -p`, old version longer | **3 of 3 thrown-away version + 160 zero bytes** | 0 |
| `cp -p`, old version shorter | **3 of 3 thrown-away version, cut off** | 0 |
| `mv backup file` | **3 of 3** | 0 |
| `rsync -a` | **3 of 3** | 0 |
| `tar x` | **3 of 3** | 0 |

When every change gets today's date, the driver is right: 17,473 random steps by host and guest on one file, 0 wrong.
Emptying all caches in the guest helps, too: then it reads the restored text.

## Against this find

- **No VirtualBox was involved.** The stand-in answers the driver's questions from a normal folder. What a real host answers could differ in ways I don't know. The date it reports is the file's date, as far as I can tell from the driver's header.
- `git checkout`, editors and a plain `cp` give the file today's date. Those are right.
- The guest must have read the file before, since it was started.
- The text goes away when the guest needs the memory, unmounts the folder or restarts.
- That Explorer keeps the date is well known, but I did not test it.

## Who meets it

    needs all of these:
      VirtualBox, Linux guest with the kernel's own driver
      the guest has read the file
      an older version comes back with its own date (backup, "previous versions", unpacking an older release over the folder)
    then: every time

VirtualBox is common for learning and for development. How many use this driver and not Oracle's, I don't know.

**Until it is fixed:** `touch` the file on the host after you restored it.

## Model

`model/Restore.tla`: a host that saves and restores, a guest that looks at the date.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 26 | the guest reads the wrong text, 5 states |
| `fixed.cfg`, any other date counts | 37 | holds |

## Trial fix

`fix-sketch.diff`: "another date or another size" in place of "a later date". A sketch, not a patch. After its own writes the guest forgets the text as often as today.

## Run it

With VirtualBox, `/media/sf_share` is the folder in the guest:

    host:   echo new > app.conf;  echo old > app.conf.bak;  touch -d yesterday app.conf.bak
    guest:  cat /media/sf_share/app.conf          new
    host:   mv app.conf.bak app.conf
    guest:  cat /media/sf_share/app.conf          should be old
    guest:  modinfo vboxsf | grep filename        .../kernel/fs/vboxsf/...  is the kernel's own driver

Without it: put `fakehost.c` in the place of `fs/vboxsf/vboxsf_wrappers.c`, take `VBOXGUEST` out of `fs/vboxsf/Kconfig`,
build a User-Mode Linux kernel, and in it `python3 older.py 3`. The stand-in's host folder is `/tmp/host`.

## Your turn (no answers here)

1. The host saves the file once more after step 6. Which text does the guest read, and why?
2. Two files change places on the host (`mv a t; mv b a; mv t b`). `a` is from Monday, `b` from Friday, and the guest has read both. Which one is wrong?
3. The guest's clock is one day behind the host's. Does that change any row of the steps table?
