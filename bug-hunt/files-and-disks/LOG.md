# Log: files and disks

Source read: Linux f69035c81d7, Dec 29, 2026. Times are UTC, Dec 30, 2026.
Test machines: this container (6.18.44) and a small virtual machine with the newest kernel.

## Finds per class (limit 5 each)

| Class | Count | Finds |
|---|---|---|
| Stale decision | 1 | RAID: an old disk comes back and is believed |
| Lost wake-up | 1 | UDP: one thread sleeps while a packet waits. Weak harm |
| Memory ordering | 0 here | closed. The virtio_net lead is in `virtual-networking/` |
| No owner, two owners, starvation, unfairness, broken packet order, two controllers fighting, broken backpressure, priority inversion, batch stall | 0 | |

## Survivors

| Folder | Harm | State |
|---|---|---|
| `raid-old-disk-returns/` | Mirror holds old data, says all good | Proven on f69035c81d7 and Ubuntu 6.8.0-163. No report found |
| `udp-two-readers/` | One reader sleeps with a packet waiting | Reproduced on 6.18.44. Usually heals |
| `btrfs-replace-fstrim/` | 7 of 7 files lost | Known, fixed by d263246fbde. Worked example |

## Still open (steps for each in `OPEN-LEADS.md`)

| Lead | Phrase | Where it stands |
|---|---|---|
| Lockless RAID bitmap, slow disk that then fails | "if (degraded) return;" at the top of the cleaner | Looks once, then waits up to 30 s. Found by the model. First test run missed the window: the array was idle and the write never started |
| ext4 `buffered_iomap`: synced direct write after the file was grown | "observable only to callers that read i_disksize directly" (Oct 9, 2026) | The write returns before the new size is on disk if one other block is slower. First run: data kept. Needs a slow block to show. The mount option is off by default |
| vhost_net busy poll | `vhost_enable_notify()` result not used | Guest refills its buffers, the kick is lost, receive waits for the next send. Needs busy poll on and an old ring format |
| Shared disk tags, two disks | "wake one waiter per freed tag" | The woken waiter is over its share and sleeps again. The wake is not passed on. Heals by itself |

## Ruled out, with the reason

| Place | Why it is dead |
|---|---|
| md: spare taken out half way, no restart | `conf->fullsync` is still set and forces a full copy |
| md: spare fully rebuilt, then writes, default bitmap | One write on the healthy array raises `events_cleared` |
| md: half-copied disk returns | Its label says "half copied" (`MD_FEATURE_RECOVERY_OFFSET`) |
| md: B added while nothing is missing | `saved_raid_disk` is wiped once the array is whole |
| ext4 writeback pieces merged at the end | `io_private` is compared before a merge, so the size flag survives |
| Packet scheduler, lockless run bit | Both sides look again after setting the bit |
| veth stop and wake, tun stop and wake | Each side looks again after changing the flag |
| Async I/O, "wait for N events" | The count is worked out again after every wake |
| Pipe readers and writers | Each one woken wakes the next |
| Journal wait for a full transaction | Everyone is woken, not one |
| Buffer lock with mixed waiters | Only a longer wait, no loss |
| btrfs map of the new disk: scrub, balance, resize | They can't run beside a replace |

## Pushed

| Time | What |
|---|---|
| 09:19 | Homework for the veth page |
| 10:01 | This folder |
| 10:04 | `OPEN-LEADS.md`, and `virtual-networking/virtio-stuck-receiver/` from another hunt |
