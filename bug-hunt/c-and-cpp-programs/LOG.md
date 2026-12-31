# Hunt log: C, C++ and assembly programs outside the Linux kernel (Dec 30 and 31, 2026)

Work stopped twice, from 10:49 to 14:51 and from 16:02 to 19:55 UTC. So about 2.5 hours of the 10 were used.

Trees read: git b8df996a24, OpenZFS 767f518aa, RocksDB 06b5bfac6, PostgreSQL c2d4d393e6, HAProxy c76e1c4c0,
Valkey (Dec 30, 2026), apt 3.3.9 (Dec 4, 2026), DuckDB 2.1.0.dev (Dec 11, 2026). Test machine: 4 processors, 15 GB, no root file system or service of anyone touched.

## Found

| Page | Newer change | Older reader | Years between | State |
|---|---|---|---|---|
| [Git's clean-up deletes the work that --autostash put aside](git-autostash-cleanup/README.md) | 452b12c2e0, Feb 2026 (cruft way by default) | a03b55530a, Apr 2020 (MERGE_AUTOSTASH) and bc7f5db896, Feb 2024 | 2 to 6 | reproduced on the newest Git, trial fix works |
| [Git 2.98's rescue option saves nothing from a cut pack](git-unpack-recover/README.md) | e928a32355, Nov 2026 | 3b67d2917a, Sep 2006 (`-r`) | 20 | reproduced, first bad commit found, trial fix works |
| [HAProxy keeps requests waiting, then answers 503, while its servers have free places](haproxy-minconn-queue/README.md) | 82cd5c13a, Sep 2020 (skip the search when the queue is not empty) | f76e6cad8, May 2006 (minconn, a limit that grows with the load) | 14 | reproduced on the newest HAProxy and on 2.8, trial fix works |

| [With sparse checkout on, git switch, merge and pull overwrite your own new files](git-sparse-untracked/README.md) | 681c637b4a, Mar 2020 (a refusal became a warning) | e800ec9d72, Aug 2009 (the check that was put off) | 11 | reproduced on 2.27 to the newest Git, trial fix works, **probably reported in June 2026, not fixed** |
| [HAProxy forgets a waiting request, and then every short request waits behind a long one](haproxy-lost-place/README.md) | 82cd5c13a, Sep 2020 | cda7275ef, Dec 2024 (`ready_srv`) and `may_dequeue_tasks()` | 4 | reproduced on the newest HAProxy and on 2.8, few people meet it |
| [git stash --keep-index deletes your changes inside a submodule](git-stash-keep-index/README.md) | 556895d0c8, Oct 2019 (stash stays out of submodules) | b932f6a5e8, Jul 2019 (the inner checkout) | 0.2 | reproduced on 2.43 to the newest Git, trial fix works |
| [git switch --recurse-submodules overwrites your new files inside a submodule](git-switch-submodule-new-file/README.md) | 6e3c1595c6, Mar 2017 (trial run, then force) | verify_absent() in unpack-trees.c, which looks at files only with `-u` | about 9 | reproduced on 2.43 and the newest Git, trial fix works |
| [apt history-undo and history-rollback go the wrong way](apt-history-undo/README.md), 2 bugs | a65dca5d5, Oct 2025 (undo, redo, rollback) | 97be52d43, May 2011 (what a "Reinstall" line and an "Upgrade" line mean) | 14 | reproduced on Ubuntu 26.04 LTS and on 3.3.9, trial fix works |
| [FFmpeg's lossless JPEG-LS turns lossy with -pred plane or median](ffmpeg-jpegls-pred/README.md), low reach | 2862b6378, Nov 2015 (each codec gets its own `pred`) | the encoder, which reads the number as the allowed error | 0 | reproduced on the newest and on 6.1.1, trial fix works |
| [Change the artist of an MKV file in VLC, save, and the old artist is still there](taglib-mkv-old-artist/README.md) | d47d28f0f, Aug 2025 (TagLib 2.2 writes MKV tags) | `getTag()` of the same change, which also takes tags without a level | 0 | reproduced with Ubuntu 26.04's own VLC and on the newest TagLib, trial fix works |
| [GIMP: the screen shows a blurred part, the exported file does not](gimp-effect-moves/README.md) | 88084d0b, Jun 2026 (corrects the mask for the screen) | export, save and duplicate, which read the mask as image positions | 0 | reproduced with Ubuntu 26.04's GIMP 3.2.2 and on the newest code, trial fix works. GIMP takes no AI-made text or code |
| [LibreOffice Calc: delete a cell inside a sum, and the total stays wrong](libreoffice-stale-sum/README.md) | `shrinkRange()`: "partially overlapping, bail out" | the question "did a number change?", which looks only at the block that moves | 53e899b5638, Jul 2013 against a962f1465a8, Jun 2017: 4 | reproduced on 26.2.7 and 24.2.7, same lines in the newest source, fix written but not built. Reports must be written by a person |
| [GNOME Calendar: "All Events" cuts a 3 day trip to 1 day, deleted lessons come back, and Friday's yoga is gone](gnome-calendar-all-events/README.md), 3 bugs, the third **probably known** (issue 449) | d8e22b56, Sep 2025 (All Events: the end is the start plus 1 day) | the edit window, the views and the file, where an all day event can last many days | 0 | reproduced with mouse and keyboard in Ubuntu 26.04's 50.0 and in the newest source, trial fix works. GNOME Calendar takes nothing written by an AI |
| [poppler: you change your answer from Yes to No, and the office's copy of the form still says Yes](poppler-second-tick/README.md) | the loop that turns boxes on, which goes on after the first one | the same loop when it turns boxes off, which leaves early | same loop, in a copy of 2024 already | reproduced with mouse and keyboard in Ubuntu 26.04's Papers and in Okular, and on poppler 26.11 built here. Same lines in 26.12. Trial fix works |
| [GNOME Text Editor: the warning "File Has Changed on Disk" goes away by itself, and Save wipes out the other program's text](text-editor-lost-warning/README.md), 2 bugs | the draft that is written 3 seconds after typing | the watcher, which forgets a change when the editor is "busy" | same in 42.0 of 2022 | reproduced with real keys in Ubuntu 26.04's 50.1, trial fix works. Same lines in the newest source, not built |
| [Geany 2.1: Save overwrites a file that another program changed, and asks afterwards or never](geany-late-question/README.md) | the question that waits for a quiet moment, June 2024 | Save, which believes that the question is already on the screen | June 2024, first in 2.1 | reproduced with real keys on 2.1 and the newest source, the commit before it is right, trial fix works |
| [Nemo (Linux Mint) and Caja (MATE): Undo after a move puts the files into the wrong folder](nemo-undo-search-move/README.md) | the move, which notes for every file where it came from | Undo, which believes that all files came from the folder of the first one | since Undo exists there | reproduced with real keys, also in the newest Nemo, trial fix works. **Known in the parent program Nautilus (issue 828)**, not reported in Nemo or Caja |
| [xviewer (Linux Mint), eom (MATE), eog: flip an upright phone photo, save, and the file is upside down](xviewer-flip-portrait/README.md) | the screen: first the mark in the photo, then the click | Save: first the click, then the mark | since the fork from eog 3.14 or earlier | reproduced with real keys on the newest xviewer and on eom, a fix of 2 lines works. Not in the trackers of xviewer and eom |

## How many people can meet each find

1. GNOME Text Editor: everybody who has unsaved text in a file while another program writes the same file, and types on after the warning.
   Ubuntu's own editor, default settings, every time.
2. xviewer and eom: everybody on Linux Mint or MATE who mirrors a photo from a phone held upright and saves it. Default viewer, default settings, every
   time. The trackers could be searched: nobody has reported it.
3. poppler: everybody who fills a PDF form on a Linux desktop, when the form repeats a tick box or a Yes/No question on another page and the
   person changes the answer. Default viewer, default settings, every time. Forms that ask each question once are safe.
4. LibreOffice Calc: everybody who uses Delete Cells inside a table with totals. Default settings, every time.
5. GNOME Calendar: everybody who renames "All Events" of a repeating all day event of 2 or more days, and everybody who moves a repeating
   meeting to a new time after 1 day of it was deleted. Default settings, every time. Birthdays of 1 day are safe. The third bug is met by
   everybody who renames "All Events" of a meeting every 2 weeks, or on 2 weekdays, that came from a phone or a web calendar.
6. Nemo and Caja: everybody on Linux Mint or MATE who moves files out of a search, or merges 2 folders by a move, and then presses Undo. Default
   settings, every time. The same fault is known in Nautilus.
7. GIMP, effect on a selected part: everybody with GIMP 3.2.2 or newer who enlarges the canvas or moves the layer after it. Default settings.
8. Geany 2.1: everybody who has unsaved text in 2 files, changes the one behind with another program and uses Save All, and everybody who changes the
   open file in Geany's own terminal and then saves. Default settings, every time. Its tracker could be searched: nobody has reported it.
9. apt history-undo, history-redo, history-rollback: everybody on Ubuntu 25.10, 26.04 LTS or newer who types them for a reinstall
   or an upgrade. Default settings.
10. TagLib, MKV tags: everybody on Ubuntu 26.04 or a system with TagLib 2.2 or newer who changes the artist, genre or comment of an MKV, WebM
   or MKA file made by ffmpeg, for example in VLC. Default settings.
11. git switch with sparse checkout: everybody who uses that feature, with plain commands. Probably already reported.
12. git stash -k and git switch with submodules: people with submodules who turned `submodule.recurse` on. Plain commands.
13. git --autostash: everybody who uses it, but the rebase or merge has to stay open for 2 weeks, or somebody types
   `git gc --prune=now`.
14. HAProxy minconn: only with minconn and long requests.
15. git unpack-objects -r: only when somebody saves a broken pack, and only with Git 2.98.
16. HAProxy lost place: only with a low maxconn and long requests.
17. FFmpeg JPEG-LS: only with `-c:v jpegls -pred plane` or `median`.

None of these numbers is known. The order is a judgement.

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

- **Valkey: a replica gets a different result of `SORT ... BY ... GET ... STORE` during the new forkless full sync.**
  Real, but known: issue 5393 and pull request 5394, open since Nov 13, 2026. SORT names only 2 of the keys it reads.
- **Valkey: forkless save to a file.** Oracle: note the digest of every key, start the save, run about 500 commands of
  100 kinds during it, load the file in a second server, compare. 6 runs, 570 saves, 0 differences.
- **PostgreSQL: VACUUM FULL or REPACK says "missing chunk number 0 for toast value".** Explained and shown with one
  fixed order of steps: a row deleted by a subtransaction, its long value by the parent, a third transaction between
  them. Known (bugs 18351 and 19519), and only an error: no data is lost.
- **PostgreSQL: a snapshot older than REPACK (CONCURRENTLY) sees an empty table.** The manual says so.
- **PostgreSQL: the new index scan interface (batches).** 3 runs of 45 seconds with VACUUM, REINDEX CONCURRENTLY, REPACK
  and cursors that go back and forth. No wrong result.
- **HAProxy: `option abortonclose` in a backend, or in TCP mode, no longer does anything (c809944c1 and 9b49089c2,
  Dec 15, 2026), and no warning is printed.** Said openly in the commits, so not a find.
- **DuckDB: a transaction with DELETE, ADD COLUMN and CREATE INDEX on the new column ends in "FATAL Error", and the database is unusable
  until it is opened again.** Found by random commands, but known: issue 27615, open since Oct 21, 2026.
- **PostgreSQL: pg_dump brings back a default value that was removed.** Real, but few people meet it, so no page. Tables `a`, `b` (inherits
  a) and `c` (inherits b). `a.price` has the default 10. `alter table b alter price drop default` removes it in b and c. After dump
  and restore, new rows in c get 10, without a message. Cause: `flagInhAttrs()` compares c only with b, and b's "SET DEFAULT NULL"
  comes in the dump after c was made. Script: `random-tests/postgres-three-levels.sh`. The next-door case with generated columns is
  under repair there (bug 19773).
- **PostgreSQL: a dump with an identity column in a child table fails when the parent's column has a default.** The restore says "already has a
  default value". An error, not silent, and a rare setup.

## Dec 31: real, but few people meet them or they are known. No page

- **Engrampa 1.28.2 (MATE's archive manager, Ubuntu 26.04): add 1 file to a `.tar.zst` archive, and everything that was in it is gone.** Known cause, repair
  waiting. `engrampa --add-to=backup.tar.zst new.txt` turned an archive of 6,156 bytes into 17 bytes, which are only the new file. Reason: a list in the
  code says `.xst` instead of `.zst`, so the archive counts as 1 packed file, and adding replaces that file. Reported as issue 561 (Oct 2026), repair in pull
  request 568 (open since Dec 16, 2026). Both speak only of opening and unpacking, not of the lost files. Shown by command only: its window did not
  start here. All other kinds of archives were right.

- **qimgv 1.0.2 (Ubuntu 26.04): turn a photo and save it, and the date, the place and all other details of the photo are gone.** With real keys. A small
  viewer, so no page here. Not searched for reports.
- **eog and eom say "The image has been modified by an external application" after their own save.** Known (xviewer 60). No harm.

- **procps, `pgrep` and `pkill --nslist`: only the last name of the list counts.** Ubuntu 26.04 (4.0.4), same code in 4.0.7.
  `conv_ns()` sets `ns_flags = 0` again for every name. `pkill --ns PID --nslist uts,net sleep` should stop only programs that
  share both. It also stops one with another `uts`. Script: `random-tests/dec31/pgrep-nslist.sh`. 1 web search, no report found.
  Few people type `--nslist`.
- **shadow, `usermod -l new old`: /etc/subuid and /etc/subgid keep the old name.** 4.17.4, and 4.20.3 by reading. The renamed user
  loses the numbers that containers without root need. The manual says "Nothing else is changed", so it is written down.
- **apt modernize-sources:** a list with a `cdrom:[...]` line or `%20` in the address is rewritten into a file that apt can't read.
  apt says so and stops until the .bak is put back. 982 other random lists came out right.
- **resize2fs -z and e2undo on an image file:** resize2fs says "this can be undone", then cuts the file (fe07357f, 2005). The undo ends
  with 0, but the data behind the cut is gone. One has to type `-z`.
- **tune2fs -U on a file system with `orphan_file` and without `metadata_csum_seed`:** the next check says "Orphan file block is not
  clean". The default settings have both, so they are not hit.
- **GNU tar 1.35, `-g`:** a file replaced by a renamed directory of the same name makes the restore stop with an error. About 21 of 1,069
  rounds, all of this kind. Reports of its brothers since 2004.
- **MariaDB 11.8.6 dump:** a table with `DEFAULT nextval(...)` can't be restored (known, MDEV-20070). FLOAT loses digits (known, MySQL 43262).
- **Nautilus:** undo after a move with "Merge" puts files into the wrong folder. Same cause as the known issue 828.
- **netplan 1.2 with NetworkManager:** about 12,000 random settings. Only rare mixtures lose something, for example `pmf=3` with wpa-psk.
- **dnf5 5.4.0:** 391 rounds. Undo and rollback bring the packages back. Only the reason ("Dependency") becomes "User".
- **GnuCash 5.14:** 2,101 random books, XML to SQLite and back. Only a text that is exactly "null" gets lost.
- **LibreOffice Calc: multiply the visible rows of a filtered list with Paste Special, and the hidden rows change too (30 becomes 900).** Only a
  script or macro gets there. By hand, Calc greys out Paste for such a selection or says "Insert into multiple selection not possible".
  `ScDocument::MixDocument()` works on the whole range, the paste before it only on the visible rows. Same in 24.2.7, 26.2.7 and the newest
  source. No page, because hardly anybody meets it. The script is `random-tests/dec31/libreoffice-filter-paste.py`.
- **Rhythmbox 3.4.9 (Ubuntu 26.04): change only the title of a song, and other details are gone.** MP3: lyrics, second artist, second genre,
  conductor, loudness values, own tags, rating, and the day of the date (1999-05-06 becomes 1999). FLAC and OGG: second artist and second genre.
  M4A: own tags, second artist. It writes back only what it understood. Real, everyday, but **known**: Rhythmbox issue 211,
  "Keeps only the first metadata tag when retagging, loses the rest". No page.
- **Inkscape 1.4.3: flip or rotate a drawing in which an object is selected together with a group that holds a clone of it.** The clone is turned
  twice and lands in the wrong place. Moving works. The code handles a clone that is selected itself, not one inside a selected group.
  Similar old reports exist (Launchpad 802053), so no page.
- **Inkscape 1.4.3: ungroup a clipped group with a text in it.** Shapes keep the clip, the text loses it, so hidden letters show up.
  The text has no size yet at the moment when the code asks "does it stick out of the clip?". Few drawings, no page.
- **SQLite's own tools, newest source (3.56.0, Dec 30, 2026):** `sqldiff --primarykey` writes `WHERE k=NULL` for a row whose key column is
  empty. That matches no row, so the row stays. Without the option it is right. Rare, no page.
- **systemd 259 (Ubuntu 26.04): a timer like `OnCalendar=*-*-* 02/12:00` (02:00 and 14:00) or `02/6:00` finds no next time on the day when
  clocks go forward.** `systemd-analyze calendar` says "Infinite loop in calendar calculation". By reading `timer_enter_waiting()`, the timer
  then counts as elapsed and does not run again until it is started anew. Seen for Europe/Berlin on Mar 28, 2027 and New York on Mar 14, 2027.
  **Known and repaired** in systemd on Nov 20, 2026 (pull request 43956), so no page. Ubuntu 26.04 still has it. In India the clock never
  changes, so nothing happens there. The newest systemd was built and gave the right times in 12,000 random tries, apart from the hour that
  comes twice in autumn (known, issue 8647).
- **LibreOffice 26.2, LET:** in an English LibreOffice `=LET(q;A1;q+1)` typed with `;` gives #NAME?, while other functions take the `;`. With `,` it works.
- **TagLib: a cover hides the other tags.** A WAV file with only the old INFO tags, or an MP3 with only APE tags. After adding a cover, the list of
  properties is empty, and the next change of 1 field wipes title, artist and album. `TagUnion::properties()` takes the first tag that is
  not empty, and a cover alone counts. Newest code. No report found. No everyday program found that writes only a cover, so no page.
- **KeePassXC, merge of 2 copies:** an entry was moved (or put into the recycle bin) in one copy and changed later in the other. After merging both
  ways the 2 copies stay different: the move is forgotten. 2.7.10, same code in the newest. In about 125 rounds no password was lost.
- **GIMP 3.2.2: effects and masks on vector layers are gone after saving.** Repaired on Aug 12, 2026, still so in Ubuntu 26.04.
- **FFmpeg, ALAC with 7.1 sound:** the file gets 6.1, 1 channel is mixed away. FFmpeg prints it, and people have written about it since 2015.
- **LibreOffice Writer 26.2.7, changes recorded, then Reject All.** By script only, not clicked. The old text has to come back. About 570 random rounds, 95 of 100 did.
  Move the last but one paragraph below the last one (Ctrl+Alt+Down), Reject All: the last paragraph is "Four four.Three three.", the text of the
  other one is there twice. Do the move 2 times and Reject All: LibreOffice dies. Saved as DOCX, a paragraph that was moved leaves 1 empty paragraph after Reject All.
  All of it needs the last paragraph or DOCX, so no page. LibreOffice has many old reports about moved paragraphs, and its tracker can't be opened from here.
- **GNOME Text Editor 50:** a Latin-1 file is opened, a character that Latin-1 does not have is typed: saving fails, with a message. Loud, so no find. The rare character
  U+2029 (paragraph separator) is saved as a zero byte. Few people have it in a file.
- **libical 3.0.20 (Ubuntu 26.04): "every 2 weeks" in the wrong week when the rule says that weeks start on Saturday.** From Tue, Jan 14, 2025,
  `FREQ=WEEKLY;INTERVAL=2;BYDAY=SU,TU;WKST=SA` should give Jan 14, 26, 28. libical gives Jan 19, 21, and even the first day is missing. **Repaired** in the
  newest libical 4.1, where 14,144 random rules gave the right days.
- **Joining PDF files: a hidden layer becomes visible.** `pdfunite`, `qpdf --empty --pages` and `mutool merge` copy the pages, but not the list that says which
  layers are off (pdfunite takes the list of the first file only). **Known:** qpdf issue 672, poppler issue 398 by its title. `mutool merge` also drops the text that was filled into a form.
  `pdfunite cover.pdf form.pdf out.pdf` writes a list of form fields that points to wrong objects, but poppler and MuPDF still show the text.
- **PostgreSQL 20devel, pg_dump:** a table with 2 parents, and `ALTER TABLE ONLY parent ... SET STORAGE` on 1 of them: the restore stops with "storage parameter conflict". Loud and rare.
- **Archive manager (file-roller 44.8), code read only:** deleting or renaming one of 2 hard-linked files in a tar file leaves the other one pointing to a name that is gone. Few people have hard links in an archive. Not tried.
- **KOrganizer (newest source read, not run):** a rule such as "the 1st and 3rd Monday" keeps only its first day when the event is changed. The authors know:
  the code says "This silently changes the recurrence" and "TODO: Handle recurrences we cannot represent".

## Dec 31: held under random commands, no find

- **DB Browser for SQLite (newest source, Dec 31, 2026):** it reads the text of a table and writes it again when you change the table. About 136,000 random
  tables, with indexes, the same 14 changes to the data on the old and the new table. 253 differed. The ones looked at were all tables with 2 rules that
  say different things on a double value (`ON CONFLICT IGNORE` on one, none on the other), where the order of the rules changed. Rare, so no page. The
  old fault "changing a table empties the tables that point to it" (issue 1481) is repaired.
- **Archive manager (file-roller 44.6):** 168 random archives (zip, 7z, tar with 5 kinds of packing), strange file names, some files added a second time:
  the same files came out. **Engrampa 1.28.2:** about 160, the same, apart from `.tar.zst` above and a tab in a file name.

- **Turning photos and saving**, all kinds of orientation marks, several turns and saves: gThumb 3.12 and Gwenview 25.12 always saved what was on the
  screen. eog and eom do so for normal photos.

- **A file changed by another program while it is open with unsaved text**, then Save, with real keys: LibreOffice Writer 26.2.7 (also after Cancel, more
  typing and 75 seconds), Kate, Mousepad, gedit and Pluma all ask before they write. GNOME Text Editor and Geany do not, see the table above.

- **ImageMagick 7.1.2:** about 900 random pictures from PNG to TIFF, WebP, BMP, TGA, QOI, JPEG XL, JPEG 2000, PCX, SGI, PAM, GIF and back without loss: the same picture.

- **PostgreSQL 20devel, pg_dump and restore:** about 1,600 random databases (partitions, inheritance, NOT NULL with names, virtual columns, constraints that are not enforced):
  the copy had the same content, apart from the case above and names of constraints.
- **KDE's KCalendarCore 6.24:** 15,000 random repeat rules, the same days as python-dateutil, apart from "the last day of the year" written as BYYEARDAY=-1, which gives nothing.
- **Papers 50.2:** text boxes and drawing on a PDF page, also on a page that is turned by 90 degrees: the saved file looks the same as the screen.
- **LibreOffice Writer, fillable PDF:** check box, list, date and text come out with the right value.
- **Audacity 3.7.7:** about 30 rounds of cutting and pasting, undo gave the first sound back. The test did not run steadily, so this says little.

- **Printing, cups-filters 2.0.1 with libcupsfilters 2.1.1:** about 5,900 random jobs (copies, both sides, 2 to 9 pages on a sheet, page ranges, odd and even pages,
  reverse order): every page came out, in the right order. Mirrored pages could not be read by the test.
- **poppler 26.01, filling forms:** text boxes and lists in about 4,000 random forms were the same after saving and opening again. The tick boxes were not, see the page.
- **nano 8.7.1:** open a file, 2 to 15 random edits (cut, paste, justify, indent, comment, replace all), undo everything, redo everything: about 265 sessions,
  the file was the same each time. 1 session looked wrong because the test pressed undo too few times for a big "replace all".

- **GnuCash 5.14:** about 15,250 random books (accounts, transactions, splits, voiding, reversing), saved as XML, as SQLite and from one to the other,
  then opened again: the same each time. Budgets, scheduled transactions and invoices were not part of it.
- **Inkscape 1.4.3:** saving, grouping, group and ungroup, duplicate and delete, unlinking clones: about 3,000 random steps, the picture stayed the same.
- **GNOME Calendar:** deleting 2 events in a row, and closing the window right after a delete: both are deleted.
- **SQLite's shell and tools:** .dump, .clone, .backup, .recover, .mode insert, VACUUM INTO, sqldiff and sqlite3_rsync on about 9,770 random
  databases: the copy was the same each time, apart from the `sqldiff` case above.

| Program | Checked | Rounds |
|---|---|---|
| e2fsprogs, default features | after mke2fs, resize2fs, tune2fs, e2fsck the files are the same and the check is clean | 517 images, 3,528 commands |
| nginx 1.31.12-dev, cache, slice, gzip, HTTP/2 to the server | each page is one that the server really had | 22,643 requests |
| util-linux: hardlink, fallocate -d, sfdisk --move-data | the content stays the same | about 700 |
| mbsync 1.5.1 with Dovecot 2.4.2 | no mail lost on either side | 793 |
| shadow: useradd, usermod, groupmod, userdel | the 4 files agree with each other | 971 |
| fdupes 2.4.0, jdupes 1.31.1, rmlint 2.10.2 | after deleting doubles, each content still exists once | 533 |
| Transmission 4.1.1 | add, rename, move, "remove with data": no file of anybody else is touched | 359 rounds, 2,389 steps |
| libical 3.0.20 and 4.1, time zones | same local time as the system, 418 zones, 2025 to 2040 | 16,720 times, only St. John's in 2038 is wrong |
| jq 1.8.2 | numbers with 19 digits stay as they are | 80 commands |
| FFmpeg, flac, tta, wavpack, ffv1, utvideo, magicyuv, png, x264 lossless | the decoded picture or sound is the same | about 4,000 |

The testers are in `random-tests/dec31/`. FFmpeg's ffvhuff gave other pictures for a width like 33 or 130 with some colour formats. That is an
edge case, so it was not followed.

## Promises in the code

| Program | Promise | Written | Checked how | Result |
|---|---|---|---|---|
| HAProxy backend.c, assign_server | "if there's some queue on the backend, we know it's because all servers are full" | Sep 2020 | 20 long requests with minconn, HAProxy's own count of free places | **false**, 18 free |
| HAProxy backend.c, srv_redispatch_connect | looking at the queue again is "not needed for backend queues, already handled" (5541d4995) | Jul 2024 | the same | **false**, same find |
| HAProxy backend.c, assign_server_and_queue | "another stream will be running, and will dequeue us eventually" | Dec 2024 | 1 long request, 2 quick clients | **false**, waits for the long one |
| Git unpack-trees.c, unpack_trees | "is not an error, but just a warning" | Mar 2020 | random commands, no typed line may get lost | **false** for one of the two calls |
| Git odb/source-files.c | "Geometric repacking uses cruft packs, so we don't have to prune separately" | 2025 | stash commit of a stopped rebase, 2 clean-ups | **false** for the rebase files |
| PostgreSQL pg_dump, flagInhAttrs() | a child without the default of its parent gets "SET DEFAULT NULL" in the dump | Feb 2023 and older | 1,552 random databases, dump, restore, dump, compare | **false** with 3 levels |
| apt private-history.cc, InvertChange() | the turned entry is the opposite of the step | Oct 2025 | random packages and commands with the real dpkg, compare before and after | **false** for reinstall and upgrade |

That makes 10, as planned: 9 false, 1 held. None comes from OpenZFS or RocksDB.

## Other random tests

- `random-tests/apt-commands.py`: random package archives, random apt commands, real dpkg in a small root. Checks: nothing broken,
  autoremove takes no needed or manual package, held packages stay, the log tells what happened, undo brings back the state before.
  Only undo failed.
- `random-tests/postgres-dump.py`: see above.
- `random-tests/duckdb-storage.py`: the same random commands on a file with checkpoints and in memory. More than 600 rounds, 1 difference
  (the known issue above).

## Git, random everyday commands

`random-tests/nothing-lost.py`: 90 kinds of commands and 15 kinds of edits, random settings and attributes. 385 rounds
without sparse checkout: no typed line lost. Losses after `update-index --assume-unchanged` are left out, the manual
warns about them.
With submodules (`SM=1`) 41 of 172 rounds showed a loss on the newest Git. Two causes became pages, a third is the empty
submodule folder. The rest was not explained.
**Clean-up and worktrees:** same random commands in 2 repositories with 3 worktrees each, clean-ups with limit "now" only in
the first one, with the autostash fix in place. 804 rounds, 6 differences. All 6 used FETCH_HEAD or AUTO_MERGE after the
clean-up had removed their objects. No find.
**Clean-up in a partial clone:** a server, a colleague and a partial clone. After each clean-up every object that is needed
must be here or on the server. 254 rounds, 0 losses.
**`gc.auto = 0` and the new default clean-up (Feb 2026):** was a hole, already repaired by 29364f1624 (May 2026).

| HAProxy, all | when nothing runs, `served`, `cur_sess` and the queues are 0 (they are added and taken away in about 20 places) | | 78,212 requests with 7 balance methods, 4 servers each, servers taken down and changed all the time, clients that hang up. Then read with a debugger | **held** |
| Git submodule.c and unpack-trees.c | "force = 1", everything was checked | Mar 2017 | random commands with submodules | **false** for new files |
| Git builtin/stash.c | stash does not go into submodules | Oct 2019 | the same | **false** with `-k` |

## rsync 4.0.0dev (341bdb10, Dec 29, 2026)

Random trees, 1 to 3 copies with edits between them, 40 kinds of options (in place, sparse, hard links, fuzzy, delta,
compression, backup, link-dest). When rsync ends with 0, the copy must equal the source. 4,007 rounds, 1 difference, and
that one is a time on two names of one file without `-H`. No find.

## Remark on the field

OpenZFS and RocksDB are searched by other people's AI every day: many of this month's fixes there name one as co-author.
Git, PostgreSQL extensions and smaller tools look less crowded.
