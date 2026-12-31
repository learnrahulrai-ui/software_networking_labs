# Bug hunt: index

Everything found in the December 30, 2026 hunt, on one page. Source tree for the kernel work: mainline Linux
f69035c81d7 (Dec 29, 2026). Each row links to the page that holds the full write-up, the steps and the model.
The state of each row is copied from that page, not decided here.

- How the hunt works: [METHOD.md](METHOD.md)
- Projects looked at, and their rules on AI help: [PROJECTS.md](PROJECTS.md)

States used below:
- **proven, not reported**: reproduced on a real machine or in the model, and no earlier report or fix was found.
- **known, fix posted**: real and reproduced, and someone has already posted a fix that is not merged yet.
- **known, fixed**: already fixed upstream. Kept here as a worked example.
- **not proven**: the model or the source points to it, but it was not seen on a real machine.
- **tool**: a test harness, not a finding.

## Networking

| Finding | State | Page |
|---|---|---|
| veth lost wake-up on ARM64 (the Cloudflare bug) | known, fixed (commit 3eebbf8fa99, CVE-2026-157723) | [veth-lost-wakeup](../virtual-networking/veth-lost-wakeup/README.md) |
| virtio_net receiver stuck, find 1: callbacks disabled after hand-over | proven, not reported | [virtio-stuck-receiver](../virtual-networking/virtio-stuck-receiver/README.md) |
| virtio_net receiver stuck, find 2: write order, same shape as veth | not proven (model only) | [virtio-stuck-receiver](../virtual-networking/virtio-stuck-receiver/README.md) |
| virtio_net write-order lead (older note, now folded into the two above) | not proven | [virtio-net-lead.md](../virtual-networking/veth-lost-wakeup/virtio-net-lead.md) |
| UDP: one reader sleeps while a packet waits | proven, weak harm (usually heals) | [udp-two-readers](files-and-disks/udp-two-readers/README.md) |

Background labs that came with the repo: [TUN/TAP backpressure race](../virtual-networking/tun-backpressure-race/README.md),
and the veth page's [homework](../virtual-networking/veth-lost-wakeup/homework/) (an x86 version that runs, and an ARM
version not yet run on ARM).

## Files and disks

Log: [files-and-disks/LOG.md](files-and-disks/LOG.md)

| Finding | State | Page |
|---|---|---|
| An old RAID disk comes back and is believed (mirror holds old data, says all good) | proven, not reported | [raid-old-disk-returns](files-and-disks/raid-old-disk-returns/README.md) |
| ext4: a confirmed save is lost in a power cut because the file was just defragmented (PostgreSQL loses orders) | proven, not reported | [ext4-defrag-loses-saves](files-and-disks/ext4-defrag-loses-saves/README.md) |
| Containers on ext4: the first save to a file from the image is lost in a power cut | proven, not reported | [container-first-save-lost](files-and-disks/container-first-save-lost/README.md) |
| Containers on btrfs: `chmod` a file from the image, and a power cut leaves it empty (an SQLite database too) | proven, not reported | [container-empty-file-btrfs](files-and-disks/container-empty-file-btrfs/README.md) |
| btrfs folder shared over NFS: confirmed renames and deletes are gone after the server loses power | proven, not reported | [nfs-on-btrfs-nobody-saves](files-and-disks/nfs-on-btrfs-nobody-saves/README.md) |
| **FAT32 (USB sticks, boot partitions): a renamed file has 0 bytes after a power cut** | reproduced. The mechanism was first described in systemd issue 45507 (Dec 2026); no kernel report found | [fat-rename-empties-file](files-and-disks/fat-rename-empties-file/README.md) |
| **SMB share, every Ubuntu kernel tried (6.8 to 7.0): a file is edited and renamed, the other machine opens the new name and gets the old text; the new lines of a rotated log read as zero bytes** | proven. The same cause was repaired in 2021 for SMB 1 only; no report found for today's SMB 3 | [smb-rename-brings-old-text](files-and-disks/smb-rename-brings-old-text/README.md) |
| **Folder shared with a virtual machine over 9p (`cache=mmap`, Lima's default with QEMU), guest kernel 6.4 or newer: one line from the guest wipes out what the host just wrote to the same file** | proven, not reported | [vm-share-guest-undoes-host](files-and-disks/vm-share-guest-undoes-host/README.md) |
| **VirtualBox shared folder, the kernel's own driver: you put an older version of a file back, and the Linux guest keeps the newer one** | proven with a stand-in for VirtualBox, not reported | [virtualbox-restored-file-ignored](files-and-disks/virtualbox-restored-file-ignored/README.md) |
| **NFS, server 6.18 or newer (Ubuntu's 7.0 too): a log that one computer is writing keeps last week's date for all others, and a clean-up by date deletes it** | proven. Half of it known to the developers since October 2026, repair on its way | [nfs-log-keeps-old-date](files-and-disks/nfs-log-keeps-old-date/README.md) |
| **Two Linux machines on an SMB share, kernels newer than 6.8 (Ubuntu's 7.0 too): a small write by one turns up to 4 KB of the other's new text into zeros** | proven, not reported | [smb-zeros-over-other-machine](files-and-disks/smb-zeros-over-other-machine/README.md) |
| **Two Linux machines on a Samba share take turns with a file lock: the second one can read the old file, and one change is lost** | proven, not reported | [smb-lock-reads-old-file](files-and-disks/smb-lock-reads-old-file/README.md) |
| Linux client of an SMB share: a rename or delete is called saved while it is only in the server's memory | proven, objected to in 2018, still there | [smb-folder-save-is-empty](files-and-disks/smb-folder-save-is-empty/README.md) |
| btrfs: the mount options `dirsync` and `sync` are accepted and do nothing for renames, deletes and new names | proven, not reported | [btrfs-ignores-dirsync](files-and-disks/btrfs-ignores-dirsync/README.md) |
| btrfs: a disk replacement started during a backup freeze turns the file system read-only | proven, not reported (rare, no data lost) | [btrfs-frozen-replace](files-and-disks/btrfs-frozen-replace/README.md) |
| btrfs: replacing a disk while fstrim runs loses files | known, fixed (commit d263246fbde) | [btrfs-replace-fstrim](files-and-disks/btrfs-replace-fstrim/README.md) |

## RAID, volumes and block layer

Log: [block-and-raid/LOG.md](block-and-raid/LOG.md), [block-and-raid/nvme/LOG.md](block-and-raid/nvme/LOG.md)

| Finding | State | Page |
|---|---|---|
| Mirror moved to bigger disks: after a restart the old disks are back, with the old files (mdadm) | proven, not reported | [old-disks-come-back-after-grow](block-and-raid/old-disks-come-back-after-grow/README.md) |
| Both halves of a mirror ran alone once: adding one back makes no copy | proven, not reported | [split-mirror-called-in-sync](block-and-raid/split-mirror-called-in-sync/README.md) |
| btrfs: defragment a folder, and MariaDB in it kills itself | proven, not reported | [defrag-kills-database](block-and-raid/defrag-kills-database/README.md) |
| RAID 10: pause a grow, or restart in the middle, and moved blocks read wrong | proven, not reported | [raid10-paused-grow-reads-wrong-place](block-and-raid/raid10-paused-grow-reads-wrong-place/README.md) |
| LVM RAID: a second command during a reshape fills the volume with wrong pages | proven, not reported | [lvm-raid-reshape-loses-writes](block-and-raid/lvm-raid-reshape-loses-writes/README.md) |
| RAID 5 parity goes wrong, and untouched files come back as garbage | proven, not reported | [raid5-parity-goes-wrong](block-and-raid/raid5-parity-goes-wrong/README.md) |
| A cached volume throws away its only safe copy on a power cut | proven, not reported | [cached-volume-loses-saves](block-and-raid/cached-volume-loses-saves/README.md) |
| A moved volume stops passing on "save now" | proven, not reported | [moved-volume-loses-saves](block-and-raid/moved-volume-loses-saves/README.md) |

## Containers, process exit and memory groups

Log: [containers/LOG.md](containers/LOG.md)

| Finding | State | Page |
|---|---|---|
| The memory killer skips a process whose main thread has exited | known, fix posted (not merged) | [killer-blind-spot](containers/killer-blind-spot/README.md) |
| A removed group keeps counting as "frozen" in its parent | known, fix posted (not merged) | [removed-frozen-group](containers/removed-frozen-group/README.md) |
| Random tester for groups (freeze, stop, trace, move, kill) | tool | [random-tester](containers/random-tester/README.md) |

## Borders between container projects

Log: [container-borders/LOG.md](container-borders/LOG.md)

| Finding | State | Page |
|---|---|---|
| Container output goes missing, and the command still says success (conmon) | proven, not reported | [conmon-lost-output](container-borders/conmon-lost-output/README.md) |
| Starting one container switches off memory protection for the whole machine (crun) | proven; fixed in runc and posted for youki, open in crun | [crun-host-options](container-borders/crun-host-options/README.md) |

## Programs outside the kernel (C, C++)

Log: [c-and-cpp-programs/LOG.md](c-and-cpp-programs/LOG.md)

| Finding | State | Page |
|---|---|---|
| Git's clean-up deletes the work that --autostash put aside | proven, not reported | [git-autostash-cleanup](c-and-cpp-programs/git-autostash-cleanup/README.md) |
| Git 2.98's rescue option saves nothing from a cut pack | proven, not reported | [git-unpack-recover](c-and-cpp-programs/git-unpack-recover/README.md) |
| HAProxy keeps requests queued and then answers 503 while its servers have free places | proven, not reported | [haproxy-minconn-queue](c-and-cpp-programs/haproxy-minconn-queue/README.md) |

## What could not be checked from here

- lore.kernel.org and git.kernel.org were out of reach, so mailing-list searches for an earlier report are limited. Each
  page says what it could and could not check.
- The reproducer for the virtio_net find is held back, because it stalls a receive queue on an unfixed kernel. It is
  available on request. Everything else here is safe to run on a test machine you own.
- One more find is held back and not on this branch: a whole-machine crash that any local user could set off. By the
  hunt rules a thing that crashes a machine is reported, not published. It is noted in the containers log.
