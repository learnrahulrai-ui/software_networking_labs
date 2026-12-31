# GIMP: you blur a part of a photo, the screen shows it blurred, the exported file does not

Status: **reproduced with Ubuntu 26.04 LTS as it comes** (GIMP 3.2.2) and with the newest code (31b7e61, 3.3.1, Dec 30, 2026).
A small trial fix works here for the cases below. The steps were done through GIMP's own Python interface, not by mouse.

**Read this first: GIMP's README does not allow AI-made code or text, wants reports in your own words, and gives no credit for
a find made by a bot.** So this page is for learning. Whoever reports it has to see it with their own eyes first.

## What you see

![Left the screen, right the exported PNG](screen-and-file.png)

This was done with mouse and keyboard in Ubuntu 26.04's GIMP 3.2.2, all settings as they come: select the card line, Filters, Blur, Pixelize, OK,
Image, Canvas Size, height 500, Center, Resize, Export As. Left is the screen, right is the PNG file. The number is made up.

1. Open a photo. Select a part, for example a number plate. Filters, Blur, Pixelize.
2. Image, Canvas Size, make it larger on all sides. Or move the layer.
3. The screen is right: the plate is hidden. Export as PNG or JPEG. In the file the blur sits beside the plate.

The test photo has 600 black points to hide. How many can still be read:

| step after the blur | screen | PNG | JPEG | saved as XCF and opened |
|---|---|---|---|---|
| none | 0 | 0 | 0 | 0 |
| Canvas Size, 20 more on each side | 0 | **352** | **352** | **352** |
| move the layer by 40 | 0 | **300** | **300** | **300** |
| the photo layer was moved before the blur, then Layer to Image Size | 0 | **100** | **100** | **100** |
| the same steps with `trial-fix.diff` | 0 | 0 | 0 | 0 |

Image, Duplicate gives the wrong picture too. Flatten Image, Merge Visible Layers or Merge Effects before the export gives the right one (tried).

## Two beliefs about one mask

The part you selected is stored as a mask.

- **The running effect** believes that the mask hangs on the layer. It remembers the layer's place from the moment when the effect
  was made, and does not look again.
- **Export, save and duplicate** build the effect a second time. They believe that the mask lies at fixed places in the image, and
  take the layer's place of today.

As long as the layer stays, both are the same. When a layer moves, GIMP moves the layer's own mask with it (`gimp_layer_translate()`),
but nobody thinks of the masks of its effects.

**New change, old reader.** 88084d0b (Jun 2, 2026) corrects the mask when a layer changes its size. It makes the screen right, and it
moves the mask away from what export reads. Same steps, "Layer to Image Size" on a moved layer:

| | screen | file |
|---|---|---|
| 3.2.2, before that change | 100 points readable | 0 |
| newest | 0 | 100 points readable |

The model said so before the program was asked.

## Steps, Canvas Size

The photo begins at 0. The plate is at 60. The blur mask says 50 to 130.

| Step | layer begins at | mask, as stored | the running effect counts from | screen, blur over | file, blur over |
|---|---|---|---|---|---|
| 1. blur | 0 | 50 to 130 | 0 | 50 to 130, plate at 60 | the same |
| 2. canvas 20 larger on each side | 20 | 50 to 130 | 0 | 70 to 150, plate at 80 | **50 to 130**, plate at 80 |

## Who meets it

Everybody with GIMP 3.2.2 or newer who puts an effect on a **selected part** and moves the layer afterwards. Canvas Size moves all layers.
GIMP 3.0 has these effects too, but was not tried.
Default settings. Effects on a whole layer are right. Nobody knows how many people do this. It matters most when the blur hides
something, because the screen looks right.

## Neighbours, seen in the same tests

- **Rotate or flip the image after the blur:** the blurred part stays where it was, on the screen too. After "Rotate 90" 500 of 600 points
  are readable. A user showed this in a video on GNOME's forum in March 2026.
- **A mask on a vector layer, then rotate or scale:** after saving and opening the mask is gone. Newest code too.
- **A mask on a link layer, then scale it smaller:** the same, because the layer comes back with 1 row more than its mask.
- **Merge Effects on a link layer:** after saving and opening the merged effect is gone.
- **Effects and masks on vector layers get lost by saving:** in 3.2.2 only, repaired on Aug 12, 2026 (05cabf1b, issue 16482).

## Checked

- With mouse and keyboard in 3.2.2: Pixelize on a selection, Canvas Size, Export As PNG. The picture above.
- `photo.py`: 17 steps, 2 effects, screen against PNG, JPEG and XCF, on 3.2.2, the newest code, and the newest code with the trial fix.
- The model: today's rule keeps the screen right in 50 states and breaks the file after 1 move. The fixed rule holds in 25 states. The state
  before June 2026 is caught as wrong on the screen.
- GIMP's changes since September 2024 with "mask" and "filter" in the title: none is about moving a layer.
- 4 web searches: the video above, nothing about a file that differs from the screen.

## Not checked

- **GIMP's own list of reports could not be searched from here.** It may be known there.
- The trial fix was not tested with Undo.

## Run it

`bash try.sh` on Ubuntu 26.04, or `bash try.sh /path/to/gimp-console-3.3`.
`java -cp tla2tools.jar tlc2.TLC -deadlock -config today.cfg EffectMask.tla` (also today-screen.cfg, fixed.cfg, knownbug.cfg)
`random-drawings.py` is the random tester that found it.
