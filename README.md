# SampleGrab

Grab a sample from a YouTube link on your phone, set IN/OUT, chop it, hit the chops on 16 MPC-style pads, and save the WAVs to your phone or straight to a folder on your PC.

How it works: the app lives on Netlify (https://samplegrab.netlify.app), so it always opens, even when the PC is off. Your **PC** does the downloading (yt-dlp) when it's on, and your **phone** does the chopping. A Cloudflare Tunnel connects the two.

- **PC on:** paste a link → grab → chop → save.
- **PC off:** chop anything in **Crate → On this phone** (your last 25 grabs are kept on the phone automatically), or open an audio **File**. Saving to the phone works too. Only grabbing and **Send to PC** wait for the PC.

```
Phone (browser)  ──https──>  grab.aswstudio1.com  ──Cloudflare Tunnel──>  your PC (server.py + yt-dlp)
```

---

## 1. Set up the PC (one time)

1. Install **Python 3** from python.org. On the first installer screen, tick **"Add python.exe to PATH"**.
2. Optional but recommended: install **ffmpeg** (`winget install Gyan.FFmpeg`) and **Deno** (`winget install DenoLand.Deno`). Newer yt-dlp versions use Deno to read YouTube pages.
3. Unzip this folder somewhere, e.g. `C:\SampleGrab`.
4. Double-click **start.bat**. It grabs the newest `server.py` from GitHub, updates yt-dlp, then starts the server and shows your **PIN**. To update SampleGrab on the PC, just close the window and run start.bat again.

Open `http://localhost:8787` on the PC to check that it's running.

Your files end up here:
- `SampleGrab Data\crate`: the full tracks you grabbed
- `SampleGrab Data\chops\<name>`: chops sent from your phone with **Send to PC**
- `SampleGrab Data\library\<folder>`: your sample folders, copied from the phone
- `SampleGrab Data\programs\<name>`: MPC programs (`.xpm` + WAVs), ready to copy to the SD card
- `SampleGrab Data\pin.txt`: your PIN. Edit it to change it, then restart.

## 2. Reach it from your phone (Cloudflare Tunnel)

You already have aswstudio1.com in Cloudflare, so this is free.

1. Go to the Cloudflare dashboard, then **Zero Trust → Networks → Tunnels → Create a tunnel**. Pick **Cloudflared** and name it `samplegrab`.
2. Choose **Windows**. Cloudflare shows you an install command. Run it in an **admin** Command Prompt on your PC. It installs as a service, so it starts by itself with Windows.
3. Under **Public Hostname**, set:
   - Subdomain: `grab`, Domain: `aswstudio1.com`
   - Service: `HTTP` → `localhost:8787`
4. Save. On your phone, open **https://samplegrab.netlify.app**, tap ⚙︎, check the PC address is `https://grab.aswstudio1.com`, and enter the PIN.

For a quick test without the dashboard, run `cloudflared tunnel --url http://localhost:8787`. It gives you a random `trycloudflare.com` link that changes every time.

On the same Wi-Fi only, `http://<your-PC-IP>:8787` also works. You lose the share sheet there, because phones only allow it on https.

## 3. Put it on your home screen

- **iPhone (Safari):** Share → **Add to Home Screen**.
- **Android (Chrome):** ⋮ → **Install app**. Once installed, SampleGrab shows up in the YouTube app's **Share** menu. Share a video to it and it starts grabbing right away.

## Using it

**GRAB**
- Paste a link and hit **Grab**, pick something from your **Crate**, or open a **File** that's on your phone.
- Hit **Play**, then tap **IN** and **OUT** while it plays to catch the part you want, the same way you'd record it in. Drag the flags to fine tune. Use pinch or the zoom buttons for detail, and **Loop** to check it.
- Hit **Chop this part**.

**CHOP**
- **TAP CHOP**: tap it once to start playback, then tap on every hit. Each tap snaps to the nearest attack and zero crossing.
- **Even slices**: splits into 2/4/8/16/32 equal pieces.
- **Find hits**: detects the transients. Use the sensitivity slider to get more or fewer.
- Tap near a marker to select it. Drag it, nudge it with ◀ ▶ (fine) or ◀◀ ▶▶ (10 ms), or **Del** it.
- The pads use the MPC layout (A01 at the bottom left), with up to 64 chops across banks A–D.

- Tap **Name & save chops** when you're done.

**SAVE**
- Pick a folder (or **＋ New**), like "Dec Soul Digs". Folders build up over time from many YouTube grabs.
- **Name them all** gives every chop a base name plus a number. Then tap any name to change it (HornStab, Vox Hey…). ▶ plays it, and untick the ones you don't want.
- **Add to folder** saves them on the phone as 16-bit, 44.1 kHz WAVs with tiny fades.
- **Other ways** still lets you share the WAVs or download a ZIP without using folders.

**FOLDERS**
- Your sample folders live on the phone, so they work with the PC off.
- When the PC is on, new samples copy over to `SampleGrab Data\library\<Folder>\` automatically.
- Tap a folder to play, rename, move or delete samples. **More…** sends the folder to the PC, downloads it as a ZIP, or renames/deletes it.
- **Make a program** puts the folder's samples on pads A01 onward and opens PROGRAM.

**PROGRAM**
- Tap a pad, tap samples to hear them, and tap ⤵ to put one on the pad. The next pad gets picked for you. Samples can come from any folder.
- **Fill from folder** fills the empty pads from the selected pad onward. **Clear pad** takes a sample off.
- Programs save on the phone as you go. Use the picker to switch, **＋ New** to start another, **More…** to copy or delete.
- **Export for MPC** downloads `Name.zip`: a `Name` folder with `Name.xpm` (MPC 2.x drum program), the WAVs, and `Name_mpa.json` (for Supreme MPA). Unzip it, copy the folder to the SD card, and load `Name.xpm` from the MPC Browser.
- **Send to PC** puts the same folder in `SampleGrab Data\programs\Name\`, ready to copy onto the SD card.

## Troubleshooting

- **No sound on iPhone:** turn the silent switch off, or update iOS. Newer versions play even when it's on.
- **A grab fails with "Sign in to confirm" or a format error:** YouTube changed something. Close the window and run start.bat again, which updates yt-dlp. If it keeps happening, install Deno (see step 1).
- **"Wrong PIN":** check `pin.txt` on the PC, then tap ⚙︎ in the app.
- **Other sites:** most links yt-dlp supports work too, such as SoundCloud, Bandcamp and Instagram.

Grab only what you have the right to use. Clear your samples before you release anything.
