----------------------------- MODULE LostWarning -----------------------------
\* A text editor shows a file. Another program can write the same file.
\* The editor watches the file and warns. It also keeps a draft of unsaved text in another place.
EXTENDS Naturals

CONSTANTS Mode,    \* "today", "fixed", or "nopause" (no pause at all: the fault that the pause was made for)
          Max      \* how many times the file is written

VARIABLES disk,    \* number of the version on the disk
          base,    \* the version that the text in the window comes from
          warning, \* the yellow bar "File Has Changed on Disk"
          event,   \* the system has told the editor that something changed, the editor has not looked yet
          unsaved, \* there is typed text that is not in the draft yet
          saving,  \* the editor's own save has written the file but is not finished
          lost     \* somebody's version was overwritten and no warning was on the screen
vars == <<disk, base, warning, event, unsaved, saving, lost>>

Init == disk = 0 /\ base = 0 /\ warning = FALSE /\ event = FALSE /\ unsaved = FALSE /\ saving = FALSE /\ lost = FALSE

OtherProgram == ~saving /\ disk < Max /\ disk' = disk + 1 /\ event' = TRUE /\ UNCHANGED <<base, warning, unsaved, saving, lost>>
Look == event /\ event' = FALSE /\ warning' = (disk # base) /\ UNCHANGED <<disk, base, unsaved, saving, lost>>
Type == ~saving /\ unsaved' = TRUE /\ UNCHANGED <<disk, base, warning, event, saving, lost>>

\* A few seconds after typing: the text goes into the draft, which is another file.
Draft ==
  /\ unsaved /\ ~saving
  /\ unsaved' = FALSE
  /\ IF Mode = "today" THEN warning' = FALSE /\ event' = FALSE   \* the watcher is paused and forgets
                       ELSE UNCHANGED <<warning, event>>
  /\ UNCHANGED <<disk, base, saving, lost>>

\* The user presses Save, when the editor has had time to look at the file.
Save ==
  /\ ~saving /\ ~event /\ disk < Max
  /\ disk' = disk + 1
  /\ lost' = (lost \/ (disk # base /\ ~warning))
  /\ unsaved' = FALSE
  /\ IF Mode = "nopause" THEN saving' = TRUE /\ event' = TRUE /\ UNCHANGED <<base, warning>>
                         ELSE base' = disk + 1 /\ warning' = FALSE /\ event' = FALSE /\ UNCHANGED saving
SaveEnd == saving /\ saving' = FALSE /\ base' = disk /\ UNCHANGED <<disk, warning, event, unsaved, lost>>

Next == OtherProgram \/ Look \/ Type \/ Draft \/ Save \/ SaveEnd
Spec == Init /\ [][Next]_vars

NoSilentLoss == ~lost
WarningIsRight == (~event /\ ~saving) => (warning = (disk # base))
=============================================================================
