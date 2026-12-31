# FFmpeg's lossless JPEG-LS turns lossy when you choose a "prediction method"

Status: **reproduced on the newest FFmpeg** (a838fb30, Dec 23, 2026) and on Ubuntu's 6.1.1. A small trial fix works here.
**Low reach**: one has to type `-c:v jpegls -pred plane` or `-pred median`. Without `-pred` nothing is wrong.

## What you see

```
ffmpeg -i in.nut -c:v jpegls -pred median out.nut
```

No warning. The file is smaller (12,319 bytes and not 16,286), which looks like better packing.

| 640x480 test picture | bytes changed, gray | bytes changed, colour | biggest change |
|---|---|---|---|
| no `-pred`, or `-pred left` | 0 of 307,200 | 0 of 921,600 | 0 |
| `-pred plane` | 209,684 | 330,083 | 1 |
| `-pred median` | 261,515 | 483,513 | 2 |
| any of them, with `trial-fix.diff` | 0 | 0 | 0 |

## Two beliefs about one number

- **The option table:** `pred` is the "Prediction method": left = 0, plane = 1, median = 2. A method changes the size of
  the file, never the picture. That is so in huffyuv, utvideo and png, which have the same option.
- **The encoder:** the number is NEAR, the allowed error of each sample. 0 is lossless, 1 may be wrong by 1, 2 by 2.
  JPEG-LS has 1 fixed predictor, so there is no method to choose.

The encoder read NEAR from the common field `prediction_method` for years. 2862b6378 (Nov 2015) gave each codec its own option
and copied the names of the methods to JPEG-LS too.

## Steps

| Step | what happens | value |
|---|---|---|
| 1 | the user types `-pred median` | pred = 2 |
| 2 | the encoder sets `state.near = ctx->pred` | near = 2 |
| 3 | a sample is 100, the predictor says 98 | error 2, inside the allowed 2 |
| 4 | the encoder writes "no error" | the reader gets 98 |

## Who meets it

People who store pictures as JPEG-LS with FFmpeg and try `-pred` for a smaller file. Nobody has counted them. They are few.
The changes are 1 or 2 steps of 255, so no eye sees them. It hurts only who counts on "lossless", like a scan or an archive.

## Checked, not checked

- Checked: both versions, gray and rgb24, decoded again by FFmpeg itself.
- Checked: FFmpeg's documentation has no section on this encoder. `ffmpeg -h encoder=jpegls` calls the option "Prediction method".
- No model: there is no order of steps here, one number goes 1 way.
- Earlier reports: 1 web search and 1 search of GitHub, nothing found. FFmpeg's own ticket pages and mailing list were not searched.
- Not checked: another JPEG-LS reader.

## Run it

`bash lossless.sh ffmpeg`
