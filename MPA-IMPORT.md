# Supreme MPA: importing SampleGrab programs

SampleGrab (Al's sample grab/chop web app, samplegrab.netlify.app) builds drum programs: up to 64 pads (banks A–D × 16), each pad holding one WAV. This spec covers what Supreme MPA needs so those programs open in MPA as ready-to-play programs.

## How programs reach the phone

There are two routes, and MPA should support both.

1. **Share menu (main route).** In SampleGrab's PROGRAM tab, **Send to Supreme MPA** opens Android's share sheet with:
   - one program sheet: `<Name>_mpa.txt` (`text/plain`, JSON inside, see below)
   - the WAVs: `<Sample>.wav` (`audio/wav`), one per sample
   
   Android delivers this as `ACTION_SEND_MULTIPLE` with a list of `content://` URIs in `EXTRA_STREAM`. Web share can't send ZIPs, so the files arrive loose.
2. **ZIP file (fallback / Export for MPC).** `<Name>.zip` contains a folder `<Name>/` with `<Name>.xpm` (MPC program; MPA can ignore it), the WAVs, and `<Name>_mpa.json` (same JSON as the .txt). The user opens it from Downloads via an Import button, or MPA opens it from a "Open with" (`ACTION_VIEW`, `application/zip`).

## Program sheet (JSON)

```json
{
 "format": "samplegrab-program",
 "version": 1,
 "app": "SampleGrab",
 "name": "Horn Kit",
 "created": "2026-12-12T18:05:00.000Z",
 "files": ["HornStab.wav", "Vox Hey.wav"],
 "pads": [
  { "pad": "A01", "bank": "A", "number": 1, "index": 0,
    "sample": "HornStab.wav", "name": "HornStab",
    "frames": 24051, "sampleRate": 44100, "channels": 2 },
  { "pad": "A02", "bank": "A", "number": 2, "index": 1,
    "sample": "Vox Hey.wav", "name": "Vox Hey",
    "frames": 31200, "sampleRate": 44100, "channels": 2 }
 ]
}
```

- Identify the sheet by `"format": "samplegrab-program"`, not by file name or extension: it may arrive as `.txt` or `.json`.
- `index` is 0–63 (A01 = 0 … A16 = 15, B01 = 16 … D16 = 63). Pads that aren't listed are empty. Most programs will be 16 pads (bank A).
- The same sample can sit on more than one pad. It's listed once in `files` and referenced by more than one pad.
- `name` is the display name the user gave the chop (letters, numbers, spaces, `-`, `_`; up to 32 characters).
- Ignore unknown fields, and accept any `version` ≥ 1 that has `pads[].sample` and `pads[].index`.

## Audio

- Every WAV is PCM 16-bit, 44.1 kHz, mono or stereo (`channels`), with 2–4 ms fades already applied so they don't click.
- If MPA's engine needs mono or another sample rate, convert on import, or tell Al, and SampleGrab can export that format.

## What MPA should do

1. **Receive.**
   - Add intent filters on the import activity:
     - `ACTION_SEND_MULTIPLE` and `ACTION_SEND` with `mimeType` `audio/*` and `text/plain` (use `*/*` on the multiple filter if needed, then validate)
     - `ACTION_VIEW` for `application/zip`
   - Also add an **Import program** button that opens the file picker (`ACTION_OPEN_DOCUMENT`, zip / json / txt).
2. **Find the sheet.** Read each `text/*` or small file and parse it as JSON. The one with `format == "samplegrab-program"` is the sheet. If none is found, show "This isn't a SampleGrab program."
3. **Match the WAVs.**
   - Get each shared file's name from `OpenableColumns.DISPLAY_NAME` and match it to `pads[].sample`, ignoring case.
   - If names don't match (some apps rename shared files), fall back to the order of `files[]`, since SampleGrab sends the WAVs in that order right after the sheet.
   - If a sample is missing, import the rest and say which pads are empty.
4. **Copy the samples.** Copy the WAVs into MPA's own storage, in a sample folder named after the program (for example `SampleGrab/<Name>/`). This fits Al's per-source folders idea. If a file name already exists there, add ` 2`, ` 3`. Never write over the user's existing samples.
5. **Build the program.**
   - Create a new MPA program called `name`, adding ` 2` etc. if that name is taken.
   - Put each sample on its pad: `index` 0–15 → pads 1–16. If MPA has banks or more pads, map 16–63 to them. If it doesn't, import bank A and say the rest were skipped.
   - Use MPA's default pad settings (volume, pan, tune, poly/mono).
6. **Finish.** Open the new program on the 16-pad screen, ready to play. Show a short message like "Imported Horn Kit: 16 pads."

## Test cases

- 16 pads, all different samples (the normal case)
- one sample on two pads
- 8 pads (half-full bank)
- program using banks B–D
- names with spaces (`Vox Hey.wav`)
- share from SampleGrab while MPA is closed, and while it's already open
- the same program imported twice (no overwrites, second copy gets ` 2`)
- ZIP from Downloads via the Import button
