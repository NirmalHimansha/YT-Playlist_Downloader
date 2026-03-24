#!/usr/bin/env python3
"""
YouTube Music Playlist Downloader
Downloads YouTube Music playlists with full metadata embedding using yt-dlp and FFmpeg.
"""

import os
import sys
import json
import subprocess
import shutil
import re
from pathlib import Path


# ─────────────────────────────────────────────
#  yt-dlp invocation helper
# ─────────────────────────────────────────────

def ytdlp_cmd():
    """
    Return the correct command prefix to invoke yt-dlp on this system.
    Prefers the standalone executable on PATH; falls back to
    'python -m yt_dlp' which always works after 'pip install yt-dlp'.
    """
    exe = shutil.which("yt-dlp") or shutil.which("yt-dlp.exe")
    if exe:
        return [exe]
    return [sys.executable, "-m", "yt_dlp"]


# ─────────────────────────────────────────────
#  Dependency check
# ─────────────────────────────────────────────

def check_dependencies():
    """Ensure yt-dlp and ffmpeg are available."""
    missing = []

    # Check yt-dlp (import check is reliable regardless of PATH)
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        missing.append("yt-dlp")

    # Check ffmpeg
    if shutil.which("ffmpeg") is None:
        missing.append("ffmpeg")

    if missing:
        print("\n[ERROR] The following required tools are missing:\n")
        for tool in missing:
            print(f"  * {tool}")
        print()
        if "yt-dlp" in missing:
            print("  Install yt-dlp  :  pip install yt-dlp")
        if "ffmpeg" in missing:
            print("  Install ffmpeg  :  winget install --id=Gyan.FFmpeg -e")
            print("                     OR download from https://www.gyan.dev/ffmpeg/builds/")
            print("                     and add the 'bin' folder to your System PATH.")
        print()
        sys.exit(1)


# ─────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────

def sanitize_folder_name(name):
    """Remove characters that are illegal in Windows folder names."""
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    name = name.strip(". ")
    return name or "YouTube_Playlist"


def fetch_playlist_info(url):
    """Use yt-dlp to fetch playlist metadata (no download)."""
    print("\n[->] Fetching playlist information ...")
    cmd = ytdlp_cmd() + [
        "--flat-playlist",
        "--dump-single-json",
        "--no-warnings",
        url,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"\n[ERROR] Could not fetch playlist info.\n{e.stderr}")
        sys.exit(1)
    except json.JSONDecodeError:
        print("\n[ERROR] Unexpected response from yt-dlp. Is the URL correct?")
        sys.exit(1)


def build_output_folder(playlist_info, base_dir):
    """Create and return the output folder named after the playlist."""
    title    = playlist_info.get("title") or "YouTube_Playlist"
    uploader = playlist_info.get("uploader") or ""
    folder_name = sanitize_folder_name(title + (f" - {uploader}" if uploader else ""))
    folder = base_dir / folder_name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


# ─────────────────────────────────────────────
#  Download logic
# ─────────────────────────────────────────────

def download_playlist(url, output_folder, audio_format="mp3", audio_quality="0"):
    """Download every track in the playlist as high-quality audio with full metadata."""

    outtmpl     = str(output_folder / "%(playlist_index)02d - %(title)s.%(ext)s")
    ffmpeg_path = shutil.which("ffmpeg") or "ffmpeg"

    cmd = ytdlp_cmd() + [
        # Audio extraction
        "--extract-audio",
        "--audio-format", audio_format,
        "--audio-quality", audio_quality,
        # FFmpeg
        "--ffmpeg-location", ffmpeg_path,
        # Metadata
        "--add-metadata",
        "--parse-metadata", "%(uploader)s:%(artist)s",
        "--parse-metadata", "%(album)s:%(album)s",
        "--parse-metadata", "%(release_year)s:%(meta_date)s",
        # Thumbnail -> album art
        "--embed-thumbnail",
        "--convert-thumbnails", "jpg",
        # Output
        "--output", outtmpl,
        "--no-overwrites",
        "--ignore-errors",
        "--no-warnings",
        "--progress",
        # Playlist
        "--yes-playlist",
        url,
    ]

    print(f"\n[->] Downloading to: {output_folder}\n")
    print("-" * 60)

    try:
        subprocess.run(cmd, check=False)
    except KeyboardInterrupt:
        print("\n\n[!] Download interrupted by user.")


# ─────────────────────────────────────────────
#  Summary report
# ─────────────────────────────────────────────

def report_tracks(output_folder):
    """Print a summary table of downloaded files."""
    print("\n" + "-" * 60)
    print("[OK] Download complete. Scanning output folder ...\n")

    audio_extensions = {".mp3", ".m4a", ".opus", ".flac", ".wav", ".ogg"}
    files = sorted([f for f in output_folder.iterdir()
                    if f.suffix.lower() in audio_extensions])

    if not files:
        print("  No audio files found in output folder.")
        return

    print(f"  {'#':<4} {'File':<55} {'Size':>8}")
    print(f"  {'----':<4} {'-'*55} {'--------':>8}")
    for i, f in enumerate(files, 1):
        size_kb  = f.stat().st_size // 1024
        size_str = f"{size_kb:,} KB" if size_kb < 1024 else f"{size_kb/1024:.1f} MB"
        print(f"  {i:<4} {f.name[:55]:<55} {size_str:>8}")

    print(f"\n  Total tracks : {len(files)}")
    print(f"  Location     : {output_folder}")


# ─────────────────────────────────────────────
#  Interactive prompts
# ─────────────────────────────────────────────

def prompt_url():
    print()
    print("+" + "=" * 58 + "+")
    print("|       YouTube Music Playlist Downloader  v1.1            |")
    print("+" + "=" * 58 + "+")
    print()
    while True:
        url = input("  Paste the YouTube / YouTube Music playlist URL:\n  > ").strip()
        if url:
            return url
        print("  [!] URL cannot be empty. Please try again.\n")


def prompt_format():
    formats = {
        "1": ("mp3",  "0", "MP3  (best VBR quality, ~320 kbps)"),
        "2": ("mp3",  "5", "MP3  (medium quality, ~128 kbps)"),
        "3": ("m4a",  "0", "M4A / AAC (best quality)"),
        "4": ("opus", "0", "Opus (smallest, great quality)"),
        "5": ("flac", "0", "FLAC (lossless, large files)"),
        "6": ("wav",  "0", "WAV  (uncompressed PCM)"),
    }
    print()
    print("  Select output format:")
    for key, (fmt, q, label) in formats.items():
        print(f"    [{key}] {label}")
    print()
    while True:
        choice = input("  Your choice [1]: ").strip() or "1"
        if choice in formats:
            fmt, q, label = formats[choice]
            print(f"  -> Selected: {label}")
            return fmt, q
        print("  [!] Invalid choice. Enter a number from 1 to 6.")


# ─────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────

def main():
    check_dependencies()

    url = prompt_url()
    audio_format, audio_quality = prompt_format()

    info          = fetch_playlist_info(url)
    base_dir      = Path.cwd()
    output_folder = build_output_folder(info, base_dir)

    track_count = len(info.get("entries") or []) or "?"
    print(f"\n  Playlist : {info.get('title', 'Unknown')}")
    print(f"  Uploader : {info.get('uploader', 'Unknown')}")
    print(f"  Tracks   : {track_count}")
    print(f"  Format   : {audio_format.upper()}")
    print(f"  Folder   : {output_folder}")
    print()
    input("  Press ENTER to start downloading ... (Ctrl+C to cancel)\n")

    download_playlist(url, output_folder, audio_format, audio_quality)
    report_tracks(output_folder)

    print()
    input("  Press ENTER to exit.")


if __name__ == "__main__":
    main()
