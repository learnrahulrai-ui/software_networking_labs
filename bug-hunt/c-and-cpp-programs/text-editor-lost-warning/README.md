# GNOME Text Editor: the warning "File Has Changed on Disk" goes away by itself, and Save wipes out the other program's text

**Program:** GNOME Text Editor, written in C. It is the text editor of Ubuntu's desktop and of GNOME.
**Seen in:** 50.1 as Ubuntu 26.04 LTS ships it. The same lines are in the newest source (52.alpha, b4bd479, Dec 28, 2026) and in 46.0 and 42.0,
the versions of Ubuntu 24.04 and 22.04 (read, not run).
**Harm:** text that another program wrote into the file is lost. When the user presses Save, nothing on the screen speaks of it.

![Left: the warning. Right: 6 seconds later, after 1 more word](warning-then-gone.png)

## Bug 1: steps, all ordinary, default settings

1. Open `shopping.txt` (milk, bread). Type `eggs `. Do not save yet.
2. Another program adds the line `call the doctor at 9` to the file: a script, `git pull`, a sync program, a second editor.
3. The editor shows a yellow bar: **File Has Changed on Disk**. So far all is right.
4. Type 1 more word, `and `.
5. After about 3 seconds the yellow bar is gone. Nobody closed it.
6. Look away for a moment, come back, press Ctrl+S.
7. The file is now `eggs and milk`, `bread`. The doctor's line is lost.

If nobody types in step 4, the bar stays.

### The two beliefs

| Who | What it believes about "the file has changed" |
|---|---|
| The watcher, `editor-buffer-monitor.c` | When the editor is busy writing, it writes **this file**. So on a pause it forgets what it has seen: `self->changed = FALSE` |
| The draft, `_editor_document_save_draft_async()` in `editor-document.c` | 3 seconds after typing it writes the text into a draft, **another file**. It calls `_editor_document_mark_busy()`, only to say "busy" |

`_editor_document_mark_busy()` pauses the watcher each time, for the real file and for the draft. After the pause nobody looks at the file again.

### Every value, step by step

| Step | File on disk | Text in the window comes from | Unsaved text not in the draft | Watcher's `changed` | Yellow bar |
|---|---|---|---|---|---|
| Open | version 0 | version 0 | no | no | no |
| Type `eggs ` | 0 | 0 | yes | no | no |
| 3 seconds, draft is written | 0 | 0 | no | no | no |
| The other program writes | **1** | 0 | no | **yes** | **yes** |
| Type `and ` | 1 | 0 | yes | yes | yes |
| 3 seconds, draft is written | 1 | 0 | no | **no** | **no** |
| Save | **2, without version 1** | 2 | no | no | no |

## Bug 2: the same after a restart

The computer goes down while there is unsaved text. The editor keeps such text by design and brings it back.

![After the restart](after-restart.png)

1. Type `eggs `, do not save. Shut down (Ubuntu asks, because of the unsaved text) or let the battery run out.
2. Another program adds the line to the file.
3. Open the editor. It says **Draft Changes Restored**. It does not say that the file is newer than the draft.
4. Save. The line is lost.

The program has a place for the time of the draft, `draft_modified_at`. Nothing ever writes it: the time of the draft goes into `modified_at`, which
belongs to the file, and nobody compares the two. The mark for the watcher (`etag`) is also taken from the draft instead of the file.

This second one starts with a program that was ended, which is close to the hunt's ban on recovery paths. The first one does not need it.

## Who meets it

- Everybody who has a file open in the editor with unsaved text while something else writes the same file: notes in a synced folder, a settings file that
  a program also writes, a file in a Git folder, a list that a script fills.
- No setting is needed. The draft is written 3 seconds after typing by default.
- A person who sees the yellow bar and acts at once is safe. A person who types on is not.
- How many people that is: not measured.

## Checked

- With real keys in the 50.1 of Ubuntu 26.04, on a screen without a monitor: `typing`, `still` (the bar stays) and `closed`.
- `trial-fix.diff`, built on 50.1, repairs both here: the bar stays after typing, and after the restart it says "File Has Changed on Disk".
- The model: `today-warning.cfg` and `today-loss.cfg` find bug 1, `fixed.cfg` holds in 92 states. `own-save.cfg` finds the fault that the pause was
  made for: without any pause the editor takes its own save for a change from outside. The model does not cover bug 2.

## Not checked

- The newest source was read, not built: it needs a newer GTK than Ubuntu 26.04 has.
- Sync programs such as Nextcloud or Dropbox. The other program here was a shell.
- With the warning on the screen, Save still overwrites the file without a question. That is how the program is made, so it is not counted here.
- **Earlier reports:** 3 web searches found nothing about this program. GNOME's own tracker (gitlab.gnome.org) can't be opened from here, so it was
  **not** searched. The fault is there since 42.0 (2022), so somebody may have reported it. Search there first for "changed on disk", "banner" and "draft".

## Rules of the project

CONTRIBUTING.md of the program says nothing about AI help. Other GNOME programs do not accept it (GNOME Calendar, GIMP), so ask or say it openly.
Try the steps by hand first. It takes 1 minute, with `echo "call the doctor at 9" >> shopping.txt` in a terminal beside it.

## Files

- `scripts/try.sh typing`, `still` or `closed`: the 3 cases in the real program, with pictures.
- `LostWarning.tla` and 4 `.cfg` files: the model.
- `trial-fix.diff`: only to show that the cause is right.
- `worksheet.md`: the questions without the answers.
