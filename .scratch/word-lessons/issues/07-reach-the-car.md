# Decide how Word lessons reach the car
Type: grilling
Status: resolved
Blocked by: 

## Question

HITL. Word lessons go in the same lesson folder the app already reads ([Decide how the app shows Word lessons](04-app-words-list.md)). How does a finished `Words_NN.mp3` + `.json` get from the Mac into that folder on the car: the way the course lessons got there (USB stick, phone, something else), and what the owner does each time a new Word list is ready? And on the Mac side: is making a Word lesson one command the owner runs (or asks Claude to run), what it is called, and where the finished files land for copying.

## Answer

Agreed with the owner on 2026-12-18. Facts it rests on: the course lessons sit in `Pimsleur/` on the car's removable storage, the app scans the picked folder four levels deep, and the Uzbek lessons reached the car as a `car/` folder (APK, `Pimsleur_UZ/`, `OQING.txt`) the owner copied over by USB ([Check that the folder picker reaches a USB stick on the car](../../byd-player/issues/11-usb-folder-check.md), `tools/out/car/`).

1. **Getting there**: finished Word lessons are gathered on the Mac in `tools/out/car/Words/`; the owner copies that `Words` folder by USB into `Pimsleur/` on the car. After new Word lessons, the whole `Words` folder is copied again over the old one; it always holds every Word lesson, so nothing is lost.
2. **Who makes them**: Claude, in a session. The owner sends a Word list; Claude normalises it, writes the text and builds the Word lessons with one command. The owner runs nothing on the Mac.
3. **The command**: a `tools/words` package shaped like `tools/uzbek`: `python -m tools.words build NN|all` (Word lessons), `check` (Speaking pause count matches the plan, no empty lines, every gap that is not a pause under 1 s), `car` (fills `tools/out/car/Words/`). Recordings are cached so a rebuild is quick.
4. **What the owner is told**: after a build, a short chat message: which Word lessons are new or changed, their word counts and minutes, and one line "copy the `Words` folder into `Pimsleur/`". An `OQING.txt` goes only once, with the app version that adds the "Words" segment, installed from a USB stick as before.
5. **A rebuilt Word lesson** keeps its file name (`Words_12`) and is overwritten; the app sees the transcript changed and drops that lesson's old Attempts, as already decided.
