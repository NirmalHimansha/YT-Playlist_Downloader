# YouTube Music Playlist Downloader

Downloads entire YouTube / YouTube Music playlists as high-quality audio files
with **full metadata** (title, artist, album, year, track number, album art)
embedded using **FFmpeg**.

---

## Files

| File | Purpose |
|------|---------|
| `yt_playlist_downloader.py` | Main Python script |
| `Run_Downloader.bat` | Double-click launcher (Windows) |
| `Setup.bat` | One-time dependency installer |

---

## Quick Start

### Step 1 — Prerequisites

- **Python 3.8+** → https://www.python.org/downloads/  
  *(check "Add Python to PATH" during install)*
- **FFmpeg** → `winget install --id=Gyan.FFmpeg -e`  
  or download from https://www.gyan.dev/ffmpeg/builds/

### Step 2 — Install dependencies

Double-click **`Setup.bat`** — it installs `yt-dlp` and `Pillow` automatically.

### Step 3 — Run

Double-click **`Run_Downloader.bat`** (or `python yt_playlist_downloader.py`).

---

## How it works

1. Paste a YouTube or YouTube Music playlist URL.
2. Choose your preferred audio format.
3. The script fetches playlist metadata and creates a folder named after the playlist
   in the **same directory where you run the script**.
4. Each track is downloaded, converted by FFmpeg, and tagged with:
   - **Title** — from YouTube metadata
   - **Artist** — from uploader / music artist tag
   - **Album** — playlist name or album tag
   - **Track number** — playlist position
   - **Year / release date**
   - **Album art** — thumbnail embedded as cover image
5. A summary table is printed when done.

---

## Output formats

| # | Format | Notes |
|---|--------|-------|
| 1 | MP3 (best VBR) | ~320 kbps, widest compatibility |
| 2 | MP3 (medium) | ~128 kbps, smaller files |
| 3 | M4A / AAC | Great quality, Apple ecosystem |
| 4 | Opus | Smallest size, excellent quality |
| 5 | FLAC | Lossless, large files |
| 6 | WAV | Uncompressed PCM |

---

## Folder structure example

```
My Playlist - ArtistName/
  01 - Song One.mp3
  02 - Song Two.mp3
  03 - Song Three.mp3
  ...
```

---

## Tips

- **Resuming**: Already-downloaded files are skipped automatically (`--no-overwrites`).
- **Unavailable tracks**: Skipped with a warning, download continues.
- **Private playlists**: Not supported — only public/unlisted playlists work.
- **Single video**: You can also paste a single video URL (not just playlists).

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `yt-dlp not found` | Run `Setup.bat` or `pip install yt-dlp` |
| `ffmpeg not found` | Run `winget install --id=Gyan.FFmpeg -e` then restart terminal |
| Album art missing in MP3 | Run `pip install Pillow` |
| Download very slow | Normal for large playlists; yt-dlp respects rate limits |
| Video unavailable errors | YouTube geo-restriction or age-gate; those tracks are skipped |
