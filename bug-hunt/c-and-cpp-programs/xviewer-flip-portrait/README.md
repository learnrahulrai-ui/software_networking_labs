# Picture viewers of Linux Mint and MATE: flip an upright phone photo, save, and the file is upside down

**Programs:** xviewer (Linux Mint's picture viewer), eom (MATE's) and eog (GNOME's, Ubuntu's until it changed to Loupe). All in C, with the same code.
**Seen in:** the newest xviewer (3.4.21, 00afecd, Dec 14, 2026) and the newest eog (50.5, aa13700, Dec 26, 2026), both built here; eom 1.28.0 and
eog 49.1 as Ubuntu 26.04 ships them.
**Harm:** the photo file is changed in the wrong way. The screen shows it right until the photo is opened again.

![Opened. Flipped. Saved and opened again](flip-save-open.png)

## Steps, all ordinary, default settings

1. Open a photo that was taken with a phone held upright.
2. Edit, **Flip Horizontal**. That is what people do with a selfie, so that writing on a shirt can be read. The screen shows it right.
3. Save (Ctrl+S). The screen still shows it right.
4. Open the photo again, in any program. It is **upside down**.

Flip Vertical gives the other half: the file is mirrored left to right instead.

Also wrong: photos that carry a "mirrored" mark (2, 4, 5 or 7) and are turned with Ctrl+R. The file is turned the other way. This is the only
way to meet it in eog, whose window has no Flip entry.

Right: photos without a mark, photos taken with the phone on its side, and Rotate on a normal photo.

## The two beliefs

A phone does not turn the pixels. It writes a mark into the photo, 6 for "turn me right before you show me".

| Who | What it believes |
|---|---|
| The screen, `xviewer_image_real_autorotate()`, then `xviewer_image_real_transform()` | First the mark, then what the user did |
| Save, `init_transform_info()` in `xviewer-image-jpeg.c`, also `xviewer_image_apply_transformations()` | `compose (priv->trans, priv->trans_autorotate)`: first what the user did, then the mark |

For 2 turns the order does not matter, so Rotate is right. For a turn and a mirror it does: mirror left to right, then a quarter turn, is the same as a
quarter turn and then a mirror **top to bottom**.

### Every value, photo with mark 6, hat on top, mole on the right cheek

| Step | Pixels in the file | Mark | `trans_autorotate` | `trans` | Screen | What other programs show |
|---|---|---|---|---|---|---|
| Open | lying on the side | 6 | quarter turn | none | hat top, mole right | same |
| Flip Horizontal | lying | 6 | quarter turn | mirror | hat top, mole **left** | old photo |
| Save | mirror, then turn | 1 | | | hat top, mole left | **hat bottom, mole right** |

## Who meets it

- Everybody on Linux Mint or MATE who mirrors an upright phone photo and saves it. Phones held upright normally write mark 6, some front cameras 8.
  Both fail, every time.
- How many people flip photos: not measured. The programs are the ones that open by default.

## Checked

- With real keys: xviewer newest with marks 6 and 8 (wrong) and 1 (right), eom 1.28.0 with mark 6 (wrong), eog 49.1 and newest with mark 5 and Rotate (wrong).
- `trial-fix.diff`: 2 arguments change places, in 2 functions. With it xviewer is right for marks 5, 6 and 8, eog for 5 and 6.
- The model, all 8 marks and up to 3 clicks: `today.cfg` finds it in 2 steps, `fixed.cfg` holds (168 states), `today-why-unnoticed.cfg` shows that photos
  without a mark, and photos that are only turned, are always right.
- gThumb 3.12 and Gwenview 25.12, only Rotate, all marks tried were right.

## Not checked

- Real phone photos. The test photo is drawn, with the mark set by exiftool.
- eom's newest source: same lines, read, not built. Linux Mint itself: its viewer was built on Ubuntu.
- "Save as" and saving several photos at the end.
- Which phones write 2, 4, 5 or 7.
- **Earlier reports:** 11 searches in the trackers of xviewer and eom on GitHub and 3 web searches. The near ones, read: xviewer 56 and eom 202 (open since
  2018 and 2019) are about a thin strip at the edge after a flip, in photos whose size is no multiple of 16. xviewer 168 is about saving several
  photos. GNOME bug 632290 (2010) repaired "turn, then flip" for photos without a mark. None is about this. The tracker of eog (gitlab.gnome.org) can't be
  opened from here.

## Rules of the project

No rule on AI in the repositories of xviewer and eom. GNOME programs differ, some do not accept AI help. Try it by hand first: 1 minute, with your own photo (a copy).

## Files

- `scripts/try.sh xviewer 6 flip`: the case in the real program, with pictures. It draws the photo itself.
- `FlipOrder.tla` and 3 `.cfg` files: the model.
- `trial-fix.diff`: for xviewer. The same change of 2 lines fits eom and eog.
- `worksheet.md`: the questions without the answers.
