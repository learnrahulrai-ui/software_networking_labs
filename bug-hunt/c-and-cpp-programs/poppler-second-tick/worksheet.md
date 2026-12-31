# Worksheet: the second tick

Work with `poppler/Form.cc`, function `FormFieldButton::setState()`, and the file made by `scripts/form.py`. No answers here.

## Phrases to hold on to

- "kept twice"
- "the first one that fits"
- "there is only one of these"
- "go on and off together"

## Lines of attack

1. A PDF keeps an answer in 2 places. Name them. Which one does the program ask when you click? Which one does the paper show?
2. Read the loop once for turning a box on and once for turning it off. Write down after which box it ends each time.
3. Change the order of the boxes in the file. Which orders are right by luck?

## Table 1: fill it by hand

Boxes: Yes on page 1, No on page 1, Yes on page 2, No on page 2.

| Step | Value | Yes p.1 | No p.1 | Yes p.2 | No p.2 | `currentFound` | `newFound` | Loop ends at box |
|---|---|---|---|---|---|---|---|---|
| Start | | | | | | | | |
| Click Yes on page 1 | | | | | | | | |
| Click No on page 1 | | | | | | | | |
| Click Yes on page 2 | | | | | | | | |

## Table 2: a single box on 2 pages

| Step | Value | Page 1 | Page 2 | Loop ends at box |
|---|---|---|---|---|
| Start | | | | |
| Tick | | | | |
| Take the tick away | | | | |
| Click the box on page 2 | | | | |

## The hard step

In table 2, can the tick on page 2 ever be taken away by clicking on it? Say which of the 2 places the program asks before it acts.

## Go through it a second time

- Do table 1 again with the boxes in the order Yes, Yes, No, No.
- What was the reader of this loop thinking when they wrote the ways out? For which forms were they right?
- Which rule would you write as a check that runs after every click?
