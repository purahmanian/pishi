# Pishi 🐱

Free English lessons for young Persian-speaking children, made for teachers. Persian interface, English audio.
Site: https://purahmanian.github.io/pishi/

**The promise: once the page says ✓, the whole course is on the phone and needs no internet.**

## What is here
11 topics (94 words, 32 sentences, 12 chants). Each has picture cards, a full-screen class view, a listening game, sentences, a chant with a truly slow version, and a print pack. Plus mixed review, a team game and two puzzles.

## Change something
All content is in `src/course.json`; drawings in `src/art`, recordings in `src/audio`. Then:

```
python3 build.py          # pages, games, content.json
python3 build.py --pdf    # also the print packs (needs playwright + chromium)
python3 tests/offline.py  # must pass before publishing
python3 tests/lessons.py
```
Never edit `index.html`, `topics/`, `games/` or `print/` by hand: they are generated. Pushing `main` publishes.

## Rules, and why
| Rule | Why |
|---|---|
| A saved file is served from the phone first, never waiting for the network | On a throttled line the old version stayed blank for 45+ seconds |
| A download replaces a file only if its fingerprint matches `content.json` | A block page once replaced a lesson for good |
| Old copies go only after every new file has arrived | An update during an outage used to delete 25 of 30 files |
| "✓ saved" means checked, file by file | It used to say so with 5 files |
| Every lesson is one self-contained file, and the site can build one file with everything, offline | Files outlive websites |
| No names, accounts, analytics or outside requests | Children's privacy |
| Print packs name nobody and need no numbered tracks | They get passed on to people we don't know |
| Topics are a library, not weeks | The teacher picks the order |

License: CC0. Font: Vazirmatn (OFL).
