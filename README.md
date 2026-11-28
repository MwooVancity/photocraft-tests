# PhotoCraft compatibility tests (unofficial)

Raw evidence behind https://photocraft.ca: independent tests of the open-source PhotoCraft image editor (v0.23.1, tested 2026-11-27/28). Not affiliated with the PhotoCraft project.

## What is here
- `fixtures/` - input files: PSD test files from the psd-tools project (MIT, see the licence file in that folder) and two CC0 Photoshop files from OpenGameArt (creator and page listed in `results/`).
- `outputs/photocraft/`, `outputs/gimp/`, `outputs/photopea/` - each file opened and saved unchanged in that app.
- `results/*.json` - every count and measurement shown on the site (layer structures, preview pixel differences, formats, browser runs, network observations).
- `user-task/` - a real-user task done by hand in the live web editor: new 1280x720 document, gradient, headline text, Export As JPG.
- `scripts/` - the scripts used (Playwright for the browser, psd-tools for comparison, GIMP batch, Photopea embed API). Paths are relative; adjust to your machine.

## Method in one line
Open each fixture, save it unchanged, then compare with psd-tools: layer kinds and counts, and the stored composite preview (a pixel counts as changed when any RGBA channel differs by more than 2/255).

## Limits
Windows 11 and Playwright browser engines only (Chromium 148, Firefox 150, WebKit 26.4). No real Safari, Mac, iPhone or Android. Photoshop itself was not tested.

Found a mistake? Open an issue.
