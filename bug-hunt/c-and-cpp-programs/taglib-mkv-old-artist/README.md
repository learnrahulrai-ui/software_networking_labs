# Change the artist of an MKV file in VLC, save, and the old artist is still there

Status: **reproduced with Ubuntu 26.04 LTS as it comes** (VLC 3.0.23, TagLib 2.2.1) and with the newest TagLib (32682406,
Dec 30, 2026). A small trial fix works here. The fault is in TagLib, the library that VLC uses to write tags.
No report found for TagLib. A sister program in another language had the same fault and repaired it on Dec 15, 2026.

## What you see

1. Make or download an `.mkv`, `.webm` or `.mka` file that ffmpeg wrote, with an artist in it. yt-dlp uses ffmpeg too.
2. Open it in VLC, Tools, Media Information. Type a new artist and a new genre. Press Save Metadata.
3. Open the file again.

```
VLC reads      artist: OldArtist   genre: OldGenre
you type       artist: NewArtist   genre: NewGenre
save 1                                                  (VLC says: saved)
opened again   artist: OldArtist   genre: OldGenre
```

![Left just before saving, right the same file opened again](saved-and-opened-again.png)

The real VLC window of Ubuntu 26.04, used with mouse and keyboard. The new title stays, the new artist does not.

The same steps with an `.mp3` or `.m4a` show the new artist. In the MKV both names are inside now. Programs that take the last
one, like ffprobe, show the new name. VLC shows the old one. Saving again does not help.

## Two beliefs about one tag

A tag in a Matroska file can say what it belongs to: 30 is the track, 50 is the album. It can also say nothing. ffmpeg says nothing.

- **The reader, `getTag()`:** a tag that says nothing counts as the track's tag. It takes the first one that fits.
- **The writer, `setTag()`:** only a tag that says 30 is the track's tag. It removes those, and adds the new one **at the end**.

Both are in `taglib/matroska/matroskatag.cpp` and both come from d47d28f0f (Aug 2025, released in 2.2, Feb 2026).

## Steps

| Step | tags in the file | reader returns |
|---|---|---|
| 1. ffmpeg writes the file | ARTIST (nothing) = OldArtist | OldArtist |
| 2. `setArtist("NewArtist")` removes ARTIST (30) | ARTIST (nothing) = OldArtist | OldArtist |
| 3. and adds the new one | ARTIST (nothing) = OldArtist, ARTIST (30) = NewArtist | **OldArtist** |
| 4. the user saves "Third" | ARTIST (nothing) = OldArtist, ARTIST (30) = Third | **OldArtist** |

## Who meets it

- Files: MKV, WebM and MKA written by ffmpeg, with an artist, genre or comment. The title is not hit, because ffmpeg stores it elsewhere.
- Programs that change tags with TagLib 2.2 to 2.3.2 and its simple calls (`setArtist`, `setGenre`, `setComment`). VLC on Linux is one.
- Ubuntu 26.04 LTS has both. Other systems with TagLib 2.2 or newer should behave the same, not tried.
- **Not hit:** VLC's own 3.0.23 for Windows and Mac is built with TagLib 1.13.1, which can't write MKV at all. VLC 4 in the making names 2.3.2.
- Programs that use TagLib's list of properties do replace the old value.

How many people change tags of MKV files in VLC is not known. Nothing else in the file is hurt.

## Checked

- With mouse and keyboard in Ubuntu 26.04's VLC: new title, new artist, Save Metadata, opened again. The picture above.
- The model (`MkvTag.tla`): today's rule breaks after 1 save, the fixed rule holds in all 5 states, and a rule that removes nothing is caught.
- Sound and picture stay the same after a save (checked in about 600 random rounds with 16 kinds of files).
- With `trial-fix.diff`: VLC shows the new artist, and TagLib's own tests pass.
- TagLib's issues and pull requests on GitHub, 7 searches in words like "matroska artist" and "targetTypeValue": no report. Issue 1410
  is about the title only. 2 web searches: 1 hit, issue 245 of TagLibSharp2 (C#), the same fault, closed on Dec 15, 2026.

## Not checked

- VLC's own bug tracker and the TagLib mailing list were not searched directly, only through the 2 web searches.
- Which value should win when a file has 2 artists without a level.

## Run it

`bash try.sh` on Ubuntu 26.04.
`java -cp tla2tools.jar tlc2.TLC -deadlock -config today.cfg MkvTag.tla` (also fixed.cfg, knownbug.cfg)
