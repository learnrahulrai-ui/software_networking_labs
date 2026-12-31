# poppler: you change your answer from Yes to No, and the office's copy of the form still says Yes

**Program:** poppler, the C++ library that shows and fills PDF files. Ubuntu's Document Viewer (Papers), GNOME's Evince and KDE's Okular use it.
**Seen in:** poppler 26.01 with Papers 50.2 and Okular 25.12.3, as Ubuntu 26.04 LTS ships them, and in poppler 26.11 built here.
The newest release, 26.12.0 of Dec 3, 2026, has the same lines.
**Harm:** the saved or printed form holds an answer that the person took back. No error, and the screen does not show it.

![Left: the screen. Right: the 2 pages of the saved file](screen-and-saved-file.png)

## Steps, all with the mouse

1. Open a form that asks the same question on 2 pages, for example "Copy 1, for you" and "Copy 2, for the office". Both boxes belong to 1 field.
2. On copy 1, click **Yes**.
3. You change your mind. On copy 1, click **No**.
4. Save the file, or print it.
5. Copy 1 says **No**. Copy 2 says **Yes**.

With a single box it is the same: tick "I agree", take the tick away, save. On copy 2 the tick is still there.

The screen hides it: Papers does not draw copy 2 again, so copy 2 looks empty until the file is opened the next time.
In Okular copy 2 ends with **both** Yes and No ticked ([picture](okular-saved-file.png)).

## The two beliefs

A PDF keeps the answer twice: as the **value** of the field, and as the **picture** that each box shows.

| Who | What it believes |
|---|---|
| The rest of poppler, and the PDF rules | All boxes of 1 field with the same name for "ticked" go on and off together |
| `FormFieldButton::setState()` in `poppler/Form.cc`, turning on | Several boxes can have that name. It goes on after the first one |
| The same loop, turning off, or changing from one answer to another | Each name is there once. When it has found the old one (and the new one), it leaves the loop |

The two ways out:

```
if (!isOn) { break; }                      // taking a tick away: stops after the first box
if (currentFound && newFound) { break; }   // changing the answer: stops after the first Yes and the first No
```

## Every value, step by step

Boxes in the order of the file: Yes on page 1, No on page 1, Yes on page 2, No on page 2.

| Step | Value | Yes p.1 | No p.1 | Yes p.2 | No p.2 | Where the loop ends |
|---|---|---|---|---|---|---|
| Start | Off | off | off | off | off | |
| Click Yes | Yes | **on** | off | **on** | off | after all 4 |
| Click No | No | off | **on** | **on**, never reached | off, never reached | after the 2nd |

## How often

Every order of up to 4 clicks was tried, each time with a new file (`scripts/all-clicks.py`):

| Form | Wrong files, today | With the fix |
|---|---|---|
| 1 page, Yes and No | 0 of 30 | 0 of 30 |
| 2 pages, 1 tick box | 20 of 30 | 0 of 30 |
| 2 pages, Yes and No | 272 of 340 | 0 of 340 |
| 3 pages, Yes and No (up to 3 clicks) | 144 of 258 | 0 of 258 |

So it is every time, as soon as somebody changes an answer. Somebody who never changes an answer does not meet it.

## Who meets it

- Everybody who fills a PDF form on a Linux desktop, when the form repeats a tick box or a Yes/No question on another page and the person changes the answer.
- Papers is the document viewer of Ubuntu 26.04. Nothing has to be switched on.
- Most forms ask each question once. These are safe. How many forms repeat a box was **not** measured. People do have forms with repeated fields:
  Evince issue 262 ("Evince should auto-complete multi-pages pdf form immediately") and KDE bug 344776 are about repeated text fields.
- Forms made with LibreOffice Writer do not have the problem: Writer gives each box its own field (tried with 26.2). Acrobat can copy a field to
  other pages under the same name, that is where such forms come from.
- Repeated text fields are right today: about 4,000 random forms were filled and read back without a difference.

## Checked

- By hand with mouse and keyboard in Papers (both cases) and in Okular (Yes/No), on a screen without a monitor.
- The saved file was drawn by 2 programs that share no code, poppler and MuPDF. Both show the wrong tick.
- `trial-fix.diff` takes the 2 early ways out away. With it, Papers saves No and No.
- The model: `today-yes-no.cfg` and `today-tick.cfg` find the fault, `today-one-page.cfg` does not, the 2 `fixed` ones hold.
  `knownbug-234.cfg` finds an old, known fault of the same kind (only the clicked box gets the new answer, poppler issue 234 for text fields).
- Both check boxes and radio buttons, with and without the flag for "go on and off together".

## Not checked

- A real public form. The form here was made for the test (`scripts/form.py`).
- poppler's own tests were not run with the fix. Its test file for forms has no case with 2 boxes of the same name.
- Paper from a real printer. The saved file is what gets printed.
- Which commit brought the 2 ways out. poppler's repository can't be reached from here. A copy of 2024 has them already.
- **Earlier reports:** 5 web searches and KDE bug 344776 read, none is about this. poppler's own tracker (gitlab.freedesktop.org) and
  GNOME's (gitlab.gnome.org) can't be opened from here, so they were **not** searched. Search there for "setState", "same name" and "checkbox" first.

## Rules of the project

poppler's README files say nothing about AI help. Its web pages were not checked for it. Say so openly when reporting, and try the steps by hand first. It takes 1 minute.

## Files

- `scripts/form.py`: makes the form. `scripts/try.sh yesno` or `tick`: fills it in the real program and draws the saved file.
- `scripts/all-clicks.py`: every order of clicks.
- `SecondTick.tla`, `MC.tla` and 6 `.cfg` files: the model. Run `tlc2.TLC -deadlock -config today-yes-no.cfg MC.tla`.
- `trial-fix.diff`: the fix that was tried.
- `worksheet.md`: the questions without the answers.
