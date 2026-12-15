# I love you ♥ (`heart.py` + Netlify Web App)

A 4-scene generative ASCII art heart animation with 72 BPM heartbeat, 30 multilingual *"I love you"* phrases, neon crimson-rose bloom, synced live code panel, and background music — available both as a **ready-to-deploy Netlify web app** and as a **standalone Python script (`heart.py`)**.

## Scenes
1. **`phrase` (3.4s)** — Matrix-style decoding `I love / you` block ASCII with horizontal shimmer sweep and soft pink vertical ASCII rain.
2. **`form` (3.8s)** — ~1,050 glowing particles break away along swirling curved paths with 4-step trails to assemble a 3D-shaded ASCII heart.
3. **`love` (11.2s)** — 72 BPM double (`lub-dub`) heartbeat while 30 multilingual *"I love you"* phrases type in cleanly around the glowing centered `I love / you` title.
4. **`finale` (7.0s)** — Full illuminated heart with expanding radial glow waves and a seamless loop.

## Deploy on Netlify
1. Import this GitHub repository in [Netlify](https://app.netlify.com/).
2. Leave **Build command** empty and **Publish directory** as `.` (already configured via `netlify.toml`).
3. Click **Deploy site** — tap anywhere on the page to start the animation with music.

## Run Locally with Python
```bash
python heart.py                          # Live glowing desktop window
python heart.py --export heart_reel.mp4  # Render HD MP4 video
python heart.py --terminal               # 24-bit ANSI terminal animation
```
