# Worksheet: "All Events"

No answers here. Fill the tables yourself, then read the page.

## Phrases to notice

- "All day", and an end date that is the day **after** the last day.
- "All Events", "Subsequent Events", "Only This Event": 3 different writers of 1 series.
- A deleted day is a line `EXDATE:20270119T090000Z` in the file. Look at its last 7 characters.
- `g_date_time_add_days (start_date, 1)`

## Possible lines of attack

1. List every value that says how long an event is. Who writes it, who reads it?
2. An event is opened on Jan 4, but the series starts on Dec 28. What is copied from the one to the other, and what is made new?
3. What does "deleted" compare? A day? A time? Which steps change one of the two and not the other?
4. Read the commit d8e22b56. Which case did it repair? Which cases did its author have in mind?

## Table 1: rename a trip from Dec 28 to Dec 30, every week

| Step | Series start | Series end | Copy: start | Copy: end | is_all_day | Length |
|---|---|---|---|---|---|---|
| Start | | | | | | |
| Open Jan 4 | | | | | | |
| New title | | | | | | |
| Save, All Events | | | | | | |

## Table 2: a lesson at 10:00, Jan 19 deleted, moved to 14:00 from Jan 12

| Step | Start of the series | EXDATE | Start of the lesson on Jan 19 | Equal? | Shown? |
|---|---|---|---|---|---|
| Start | | | | | |
| Save, Subsequent Events | | | | | |

## Table 3: a yoga class on Wednesday and Friday, renamed with "All Events"

| Step | Rule in the file | What the edit window keeps of it | Rule written back | Fridays shown? |
|---|---|---|---|---|
| Start | | | | |
| Open Wednesday | | | | |
| New title, Save, All Events | | | | |

Phrases: "every 2 weeks", "a smaller type", "written back". Attacks: list all the values that the smaller type can have. Then look for 2 rules in a file that give the same value.

## The hard step

In table 1 only the title was changed. Say in 1 sentence why the length was touched at all.

## Go through it a second time

- Do both tables again for a lesson at 23:30 that moves to 00:30.
- Do table 2 for a week in which the clocks change.
- Which other values in the file name an exact time of 1 day of the series?
