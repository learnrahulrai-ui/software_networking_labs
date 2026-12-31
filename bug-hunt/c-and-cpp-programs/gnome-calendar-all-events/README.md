# GNOME Calendar: "All Events" cuts a 3 day trip to 1 day, deleted lessons come back, and Friday's yoga is gone

**Program:** GNOME Calendar, the calendar app of the GNOME desktop, written in C.
**Seen in:** 50.0 as Ubuntu 26.04 LTS ships it, and in the newest source (bb8fde4, Dec 28, 2026).
**Harm:** the calendar silently holds wrong days. No error, no warning.

![Before and after the rename](trip-before-and-after.png)

## Bug 1: the trip

1. Make an all day event from Monday to Wednesday that repeats, say every week or every year.
2. Open one of them. Change only the title. Press Save.
3. Choose **All Events**.
4. Every one of them is now 1 day long. Tuesday and Wednesday are gone.

In the file, before: `DTSTART 20261228, DTEND 20261231` (3 days). After: `DTSTART 20261228, DTEND 20261229` (1 day).
A change of the place, the notes or the reminder does the same, because the same code runs.

### The two beliefs

| Who | What it believes about "all day" |
|---|---|
| The edit window, the month view, the calendar file | An all day event has a first and a last day. It can last many days. |
| `apply_event_properties_to_template_event()` in `gcal-event-editor-dialog.c` | An all day event ends 1 day after it starts: `if (is_all_day) end_date = g_date_time_add_days (start_date, 1);` |

### Where it came from

Commit d8e22b56 of Sep 1, 2025 ("Fix template update when updating all events"). It repaired another case, an all day event
that was turned into one with hours, and lost the length of the long ones. So 50.0 has it.
Before that commit the end day was kept. That is from reading the old lines. The old version was not run.

## Bug 2: the deleted lesson

![Before and after the new time](lesson-before-and-after.png)

1. A piano lesson every Tuesday at 10:00. You delete the one on Jan 19, "Only This Event".
2. From Jan 12 on the lesson moves. Open Jan 12, set 14:00 to 15:00, press Save, choose **Subsequent Events**.
3. The lesson of Jan 19 is back, at 14:00.

In 50.0 **All Events** does the same. The newest version no longer offers All Events when the time was changed.

### The two beliefs

| Who | What it believes about the deleted day |
|---|---|
| The one who deletes | "Leave out the lesson at Jan 19, 10:00." Kept as an exact time: `EXDATE:20270119T090000Z` (10:00 in Berlin) |
| The one who shows the series | "Leave out a lesson only if it starts at exactly that time." The lessons now start at 14:00, so nothing is left out |

Nothing in GNOME Calendar's source reads or changes `EXDATE`. The part below it that splits the series
(evolution-data-server, `e_cal_util_split_at_instance_ex()`) copies the old times as they are.

## Bug 3: every Friday is gone (probably known, see below)

![Before and after the rename](yoga-before-and-after.png)

1. The calendar holds a yoga class every Wednesday and Friday, 18:00. It came from another program: a file, a phone, a web calendar.
2. Open one Wednesday. Change only the title to "Yoga class". Press Save, choose **All Events**.
3. Every Friday is gone.

In the file, before: `RRULE:FREQ=WEEKLY;BYDAY=WE,FR`. After: `RRULE:FREQ=WEEKLY`.
The same way, a meeting **every 2 weeks** becomes a meeting **every week**: `FREQ=WEEKLY;INTERVAL=2` becomes `FREQ=WEEKLY`.

| Who | What it believes about the repeat rule |
|---|---|
| The calendar file and the views | A rule can say "every 2 weeks" or "Wednesday and Friday" |
| `GcalRecurrence`, what the edit window keeps | A rule is one of: daily, weekly, Monday to Friday, monthly, yearly. The rest is not kept |
| `apply_event_properties_to_template_event()` | What the edit window keeps is the whole rule, so it is written back each time, also when nobody touched it |

The Schedule page of the window has a guard against this ("Only apply the new recurrence if it's different from the old one").
The "All Events" way, added in 502b3819 (Oct 17, 2022), has no guard. With the same guard there, "every 2 weeks" stays, tried here.

**Probably known.** Issue 449 of GNOME Calendar has the title "Modifying an event removes custom repetitions set up by other
calendaring software". It is older than the 2022 change. Its text could not be opened from here, so read it first. The fault is still there in the newest source.

## One more thing, perhaps meant this way

The lesson of Jan 19 was changed by hand to "Piano EXAM, 16:00, City hall". Now rename the lessons from Jan 12 on, "Subsequent Events".
The exam is gone. On Jan 19 there is a normal lesson at 10:00. evolution-data-server removes changed later days on purpose
(`remove_object_instance_cb`). Other calendars do this too, but some of them warn. GNOME Calendar does not.

## Every value, step by step

Bug 1, all day event, opened on Jan 4:

| Step | Series start | Series end | Copy in the window | Shown length |
|---|---|---|---|---|
| Start | Dec 28 | Dec 31 (the day after the last) | none | 3 days |
| Open Jan 4 | Dec 28 | Dec 31 | Jan 4 to Jan 7, "Family trip" | 3 days |
| New title | Dec 28 | Dec 31 | Jan 4 to Jan 7, "Goa trip" | 3 days |
| Save, All Events | Dec 28 | **Dec 28 + 1 = Dec 29** | not asked for its length | **1 day** |

Bug 2, opened on Jan 12:

| Step | New series starts | Left out | Lesson on Jan 19 | Shown |
|---|---|---|---|---|
| Start | (one series, 10:00) | Jan 19, 10:00 | 10:00, same as left out | no |
| Save, Subsequent Events | Jan 12, 14:00 | Jan 19, 10:00 | 14:00, not the same | **yes** |

## Who meets it

- GNOME Calendar comes with the full Ubuntu desktop (it is in the "Recommends" of `ubuntu-desktop`) and with GNOME on other systems.
- Bug 1 needs an all day event of 2 days or more that repeats: a weekend shift, a yearly holiday, a monthly visit. Most
  repeating all day events are birthdays, 1 day long, and these are safe. So it is not every user, but it needs no special setting and happens every time.
- Bug 2 needs a repeating meeting with 1 deleted day and later a new time. That is ordinary for lessons and work meetings.
- Bug 3 needs a rule that GNOME Calendar itself cannot make, so the event has to come from a phone, a web calendar or a file. Meetings
  every 2 weeks and lessons on 2 weekdays are ordinary there.
- How many people use the app: not measured.

## Checked

- All 3 bugs by hand with mouse and keyboard in the real 50.0 of Ubuntu 26.04, on a screen without a monitor, and in the newest source built on
  Ubuntu 26.04. Ubuntu's GLib is older than the newest source wants, so 1 small helper function was added to build it. It does not touch this code.
- The entry in the calendar file was read back each time through evolution-data-server 3.56.2.
- `trial-fix.diff` repairs bugs 1 and 2 in the newest version here: the trip stays 3 days, Jan 19 stays empty. `trial-fix-rule.diff` repairs
  "every 2 weeks" of bug 3 in the newest version.
- The model: `today-length.cfg` finds bug 1, `today-deleted.cfg` finds bug 2, `fixed.cfg` finds nothing in 207 states.
  `knownbug.cfg` finds the older, known fault that the 2025 commit repaired (issue 951, "becomes a 3-days-long time-based event").

## Not checked

- Calendars from Google, Nextcloud or Exchange. The first bug sits before that part, so it should be the same. Not tried.
- The fix with rules such as "every Monday and Thursday", with a new weekday, or with a change of the clocks in between.
- The older versions 46 to 49.
- **Earlier reports:** 6 web searches found none for bugs 1 and 2. 3 more found issue 449 for bug 3. GNOME's own tracker (gitlab.gnome.org) refuses this machine, so it was **not** searched.
  Issue 1223 and issue 282 came up with no title, so they have to be looked at first. Search there for "multi-day recurring" and "deleted occurrence".

## Rules of the project

GNOME Calendar's CONTRIBUTING.md **does not accept anything written by an AI: no code, no issue text**. So this page and the diff must not be
sent. Whoever reports it has to see it with their own eyes, write it in their own words, and write their own fix. By hand it takes 2 minutes.

## Files

- `scripts/try.sh trip`, `lesson`, `exam`, `yoga`, `two-weeks`: the cases in the real program, with pictures.
- `AllEvents.tla` and 4 `.cfg` files: the model.
- `trial-fix.diff` and `trial-fix-rule.diff`: only to show that the cause is right.
- `worksheet.md`: the questions without the answers.
