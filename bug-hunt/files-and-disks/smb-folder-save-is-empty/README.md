# Linux client of an SMB share: "save this folder" says yes and sends nothing

**Status:** reproduced every time on Linux f69035c81d7 (Dec 29, 2026), and with Ubuntu's 6.8.0-163 as the client of a second machine.
**Not a new idea:** a Samba developer said no to this very change in May 2018, on the samba-technical list. It went in anyway and is
still there. I found nobody who showed the loss. Checked: two web searches, seven mails of that thread. lore.kernel.org refused access.
Not sent.

**Harm:** a program saves the careful way on a share (new file, `fsync`, rename, `fsync` of the folder) and is told "saved".
The server loses power. The old file is back, or the deleted file, or the new folder is gone.

**Class:** no owner (2 of 5). Sister of `../nfs-on-btrfs-nobody-saves/`: the same sentence, copied to a place where it is not true.

**Setup:** any SMB share mounted on Linux (`mount -t cifs`). Server: Samba or ksmbd, on ext4, XFS or btrfs. Default options.

## The two beliefs

| Where | It believes |
|---|---|
| `cifs_dir_fsync()`, `fs/smb/client/cifsfs.c`, May 2018 (6e70c267e68d) | "Directory operations under CIFS/SMB2/SMB3 are synchronous, so fsync() is a dummy operation." The commit says: "As with NFS" |
| Samba and ksmbd | A rename is done when it is done in memory. Who wants it on the disk sends a FLUSH |

Over NFS the server must save a rename before it answers. There the sentence is true (on ext4 and XFS).
SMB has no such rule. It has a FLUSH request instead, and it may be sent for a folder: Samba accepts that since May 2018,
after asking Microsoft how Windows servers behave. The Linux client never sends it for a folder.

Before May 2018 the call returned an error. Now it returns "yes". The commit gives the reason:
"It breaks some database apps otherwise." Those programs asked for a save. Now they are told that they have it.

## Steps

`f` on the share holds "old text".

| Step | Program | Sent to the server | `f` in the server's memory | `f` on the server's disk | Program was told |
|---|---|---|---|---|---|
| 1 | writes `f~`, `fsync(f~)` | WRITE, **FLUSH** | old text | old text | `f~` saved, true |
| 2 | renames `f~` to `f` | RENAME | **NEW TEXT** | old text | done |
| 3 | `fsync(folder)` | **nothing** | NEW TEXT | **old text** (should be NEW TEXT) | **"saved", false** |
| 4 | server's power fails, 5 seconds later at most on ext4, 30 on btrfs | | | old text | |
| 5 | server is back, program reads `f` | READ | old text | old text | |

**The hard step is 3:** a network trace shows it best. After the rename there is silence.

## Result

Each try: one change by the client, one save of the folder, the server's disk as it is at that instant, mount, read.

| Client does, then saves the folder | Samba, ext4 | Samba, XFS | Samba, btrfs | ksmbd, ext4 | Samba, client with the trial fix |
|---|---|---|---|---|---|
| careful save of a file | gone **5 of 5** | **5 of 5** | **5 of 5** | **5 of 5** | 0 of 15 |
| mail delivery, `tmp/` to `new/` | gone **5 of 5** | **5 of 5** | **5 of 5** | **5 of 5** | 0 of 15 |
| rename | gone **5 of 5** | **5 of 5** | **5 of 5** | **5 of 5** | 0 of 15 |
| new folder | gone **5 of 5** | **5 of 5** | **5 of 5** | **5 of 5** | 0 of 15 |
| delete a file | gone **5 of 5** | **5 of 5** | **5 of 5** | **5 of 5** | 0 of 15 |
| second name for a file | gone **5 of 5** | **5 of 5** | **5 of 5** | | 0 of 15 |
| new file, `fsync` | 0 of 5 | 0 of 5 | 0 of 5 | 0 of 5 | 0 of 15 |

The same steps on a local ext4, XFS or btrfs, and over NFS to ext4 or XFS: 0 lost (`../nfs-on-btrfs-nobody-saves/`).

Two machines: Ubuntu 6.8.0-163 as the client, 6.18.44 with Samba 4.19.5 on ext4 as the server. 5 of 5:

    client reads NEW; server's disk: OLD, deleted file still there

## Who meets it

Linux machines that write to a file server over SMB and care about renames: mail folders, editors, sync tools, package stores.
Many people mount such shares. Few of them lose something, because it takes a crash of the **server** in the last seconds:

    ext4 on the server saves by itself every     5 seconds
    average age of the newest unsaved change     2.5 seconds
    1 careful save a minute                      2.5 / 60 = 1 in 24 server crashes loses one
    1 crash or power cut of the server a year    1 lost save in 24 years, for each such client

On a btrfs or XFS server the wait is up to 30 seconds: 15 / 60 = 1 in 4 crashes. Busy shares lose more.
Honest size: real and easy to show, but small for one person. Windows servers: **not tested**.

## Model

`model/NobodySaves.tla`, the same model as for NFS. There the server's hook is missing, here the client's request.

| Config | States | Result |
|---|---|---|
| `asis.cfg` | 5 | "saved", but the old name is on the disk, 4 steps |
| `fixed.cfg` (client passes the request on) | 6 | fine |

## Trial fix

`fix-sketch.diff`: open the folder on the server with the right to add files, send FLUSH, close it. 0 of 90 lost.
A sketch, not a patch. It helps with Samba. ksmbd refuses a FLUSH of a folder, so there the program now gets an error
instead of a false "saved", and ksmbd needs a change of its own.
Open question for a real one: what to answer when the server refuses. The reviewer's advice in 2018 was to
ignore only "access denied" and pass every other error on. The SMB document of that time spoke of files and pipes only,
which was the reason another developer gave for waiting.

## Run it

Use a throwaway virtual machine with Samba installed. Needs root, python3, dmsetup, `cifs-utils`.

    sudo python3 power_cut.py ext4 5 samba save,rename,delete,new
    sudo python3 power_cut.py ext4 5 local save,rename,delete,new

## Your turn (no answers here)

1. Why is a new file with `fsync` safe, but the same file after a rename not?
2. The program calls `fsync` on the renamed file once more, and not on the folder. Safe on ext4? On btrfs? Try both.
3. Which programs that you use check the result of `fsync` on a folder? Before 2018 they got an error. What did they do with it?
