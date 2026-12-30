# Hunt log: C, C++ and assembly programs outside the Linux kernel (Dec 30, 2026)

Trees read: git b8df996a24, OpenZFS 767f518aa, RocksDB 06b5bfac6, PostgreSQL c2d4d393e6, HAProxy c76e1c4c0,
Valkey (newest). Test machine: 4 processors, 15 GB, no root file system or service of anyone touched.

## Found

| Page | Newer change | Older reader | Years between | State |
|---|---|---|---|---|
| [Git's clean-up deletes the work that --autostash put aside](git-autostash-cleanup/README.md) | 452b12c2e0, Feb 2026 (cruft way by default) | a03b55530a, Apr 2020 (MERGE_AUTOSTASH) and bc7f5db896, Feb 2024 | 2 to 6 | reproduced on the newest Git, trial fix works |
| [Git 2.98's rescue option saves nothing from a cut pack](git-unpack-recover/README.md) | e928a32355, Nov 2026 | 3b67d2917a, Sep 2006 (`-r`) | 20 | reproduced, first bad commit found, trial fix works |

## Ruled out or dropped, and why

- **OpenZFS: a scrub covers only the times that one disk missed, but is written down as a full scrub.** Real, but known:
  OpenZFS pull request 20153, "Don't narrow a scrub to the txgs a device lacks", open since Dec 4, 2026.
  `dsl_scan_setup_sync()` replaces the range of the scrub by the range of the missing writes. `last_scrubbed_txg`
  (December 2024) then takes it for a full one, so `zpool scrub -C` skips the older data.
  Same cause, second place: the check scrub after a sequential rebuild, since f0b335239 (Dec 3, 2026) keeps the missing
  range of a disk that was not rebuilt.
- **OpenZFS: scan capped at its start (b33038adf, Nov 30, 2026) against the old test of the missing-write list.** Already
  repaired by d77312f92 (Dec 10, 2026).
- **Git: `git status` takes the index lock only to write (a644ad5f34, Oct 2026).** Read the check before the write. The
  whole index has to be unchanged since it was read, by checksum or by file time. No hole found.
- **Git: transfer.connectivityCheck=incremental (43157175b5, Oct 2026).** Off by default, not followed further.
- **Git: `git repack --drop-filtered` believes that every object of a partial clone can be fetched again.** Not true once
  the server has deleted it. The manual says so between the lines, and one has to type the option. Not followed.

## Remark on the field

OpenZFS and RocksDB are searched by other people's AI every day: many of this month's fixes there name one as co-author.
Git, PostgreSQL extensions and smaller tools look less crowded.
