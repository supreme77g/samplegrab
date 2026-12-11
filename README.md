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
4. Double-click **start.bat**. It updates yt-dlp, then starts the server and shows your **PIN**.

Open `http://localhost:8787` on the PC to check that it's running.

Your files end up here:
- `SampleGrab Data\crate`: the full tracks you grabbed
- `SampleGrab Data\chops\<name>`: chops sent from your phone with **Send to PC**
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

**SAVE**
- Name it, then hit **Render chops**. You get `Name_01.wav`, `Name_02.wav` and so on in pad order, at 16-bit and 44.1 kHz.
- **Save WAVs to phone** opens the share sheet. On iPhone choose "Save to Files"; on Android choose Files.
- **Send to PC** drops the WAVs into `SampleGrab Data\chops\Name\`, ready to drag into the MPC software.

## Troubleshooting

- **No sound on iPhone:** turn the silent switch off, or update iOS. Newer versions play even when it's on.
- **A grab fails with "Sign in to confirm" or a format error:** YouTube changed something. Close the window and run start.bat again, which updates yt-dlp. If it keeps happening, install Deno (see step 1).
- **"Wrong PIN":** check `pin.txt` on the PC, then tap ⚙︎ in the app.
- **Other sites:** most links yt-dlp supports work too, such as SoundCloud, Bandcamp and Instagram.

Grab only what you have the right to use. Clear your samples before you release anything.
