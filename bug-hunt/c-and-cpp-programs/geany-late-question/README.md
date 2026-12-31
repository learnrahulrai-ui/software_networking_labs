# Geany 2.1: Save overwrites a file that another program changed, and asks afterwards or never

**Program:** Geany, a small programming editor, written in C.
**Seen in:** 2.1 as Ubuntu 26.04 LTS ships it, and the newest source (36d963df, Dec 14, 2026), built here. Fedora 44, Fedora 45 and Debian testing also have 2.1.
Debian stable has 2.0, which is safe.
**Since:** commit abbe1c984 of June 14, 2024, "Avoid unwanted selection when infobar shows by mouse click in Scintilla".
**Harm:** text that another program wrote into the file is lost.

![Save All in 2.1: the terminal shows the line, Save All, the line is gone](save-all-2.1.png)

## Steps, all ordinary, default settings

**A. Save All, no question at all**

1. Open `shopping.txt` and `todo.txt` in Geany. Type something into both. Do not save yet. `shopping.txt` is in front.
2. In a terminal: `echo "call the doctor at 9" >> todo.txt`. A `git pull` or a sync program does the same.
3. Back in Geany: File, Save All (Ctrl+Shift+S).
4. The doctor's line is gone. Geany never asked and says "2 files saved".

**B. The terminal inside Geany, the question comes too late**

1. Open `shopping.txt`, type `eggs `, do not save yet.
2. In the tab **Terminal** at the bottom of Geany: `echo "call the doctor at 9" >> shopping.txt`.
3. Click into the text, press Ctrl+S.
4. The line is gone. Only now Geany asks: "The file on the disk is more recent than the current buffer. Do you want to reload it?" Reload can't bring it back.

![The terminal inside Geany](terminal-inside.png)

**C.** The same as B when any program writes the file while Geany is in front, for example a sync program.

Safe: one file, changed from another window. Geany looks at the file in front when its window comes back, and asks in time.

## The two beliefs

| Who | What it believes |
|---|---|
| `document_save_file()`, old code | After `document_check_disk_status(doc, TRUE)` the question is already on the screen and the file is locked (`doc->priv->protected`), if the file has changed. If it is not locked, writing is safe |
| `document_check_disk_status()`, since June 2024 | The question can wait for a quiet moment (`g_idle_add`), so that it does not disturb a mouse click. When that moment comes and the file is not in front, the question is thrown away |

Each is right alone. The change was made for a click with the mouse. Save calls the same function.

### Every value in case A, file `todo.txt`

| Step | On disk | File time that Geany keeps | Question waits | Locked | Who knows of the new line |
|---|---|---|---|---|---|
| Both files typed into | version 0 | 0 | no | no | nobody has to |
| The terminal writes | **1** | 0 | no | no | nobody |
| Save All, the check | 1 | **1** | **yes** | no | Geany |
| Save All, the write | **2, without 1** | 2 | yes | no | Geany |
| Quiet moment, `todo.txt` is not in front | 2 | 2 | **thrown away** | no | nobody |

## Who meets it

- A: people with unsaved text in 2 or more files, who use Save All after something else changed one that is not in front.
- B and C: people who use the terminal inside Geany, or who edit a file in a synced folder.
- How many people that is: not measured. Geany 2.1 came out in 2025, so users of older systems do not have the fault yet.

## Checked

- With real keys and mouse, cases A and C on 5 programs:

| Geany | A | C |
|---|---|---|
| the commit before abbe1c984 | asks first | asks first |
| abbe1c984 | overwrites | overwrites |
| 2.1 of Ubuntu 26.04 | overwrites | overwrites |
| newest, Dec 14, 2026 | overwrites | overwrites |
| newest with `trial-fix.diff` | asks first | asks first |

- Case B on 2.1 (overwrites) and on the newest with the trial fix (asks first).
- The model: `before.cfg` holds (800 states), `today.cfg` loses text in 3 steps, `fixed.cfg` holds (2,312 states). A first version of the fixed
  model threw the question away on a quick change of tabs, like the program does today. The trial fix keeps it.
- LibreOffice Writer, Kate, Mousepad, gedit and Pluma, same steps as C: all ask first.

![The version before the change asks before it writes](save-all-before.png)

## Not checked

- Save when closing Geany, and Save before a build. They go through the same function.
- Windows and macOS.
- **Earlier reports:** 16 searches in Geany's own tracker on GitHub and 2 web searches found none. The nearest ones, read: 4440 (an older file is copied
  over the open one, not seen), 3839 (same, closed), 1885 (wants a second question after Cancel, closed), 2133 (file times), and pull request 3909,
  which made the change: nobody there speaks of Save. The mailing lists were only covered by the web searches.

## Rules of the project

No fixed rule on AI. In issue 4652 (August 2026) the maintainers want AI help to be marked and the person who sends it to understand and own it. One of
them is said to be strongly against it. Try the steps by hand first: case A takes 1 minute.

## Files

- `scripts/try.sh behind`, `inside` or `front`: the cases A, B and C in the real program, with pictures.
- `LateQuestion.tla` and 3 `.cfg` files: the model.
- `trial-fix.diff`: only to show that the cause is right. Save shows a waiting question at once, before it writes.
- `worksheet.md`: the questions without the answers.
