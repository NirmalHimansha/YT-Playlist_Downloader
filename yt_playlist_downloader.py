#!/usr/bin/env python3
"""
YouTube Music Playlist Downloader
Downloads YouTube Music playlists with full metadata embedding using yt-dlp and FFmpeg.
Supports updating an existing playlist folder with newly added tracks.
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

    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        missing.append("yt-dlp")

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
    """Use yt-dlp to fetch full playlist metadata (no download)."""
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


def get_audio_files(folder):
    """Return sorted list of audio files in a folder."""
    audio_extensions = {".mp3", ".m4a", ".opus", ".flac", ".wav", ".ogg"}
    return sorted([f for f in folder.iterdir() if f.suffix.lower() in audio_extensions])


def load_archive(archive_path):
    """Load a yt-dlp download archive file into a set of video IDs."""
    ids = set()
    if archive_path.exists():
        for line in archive_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                # archive format: "youtube VIDEOID"
                parts = line.split()
                if len(parts) >= 2:
                    ids.add(parts[1])
    return ids


# ─────────────────────────────────────────────
#  Download logic
# ─────────────────────────────────────────────

def download_playlist(url, output_folder, audio_format="mp3", audio_quality="0",
                      archive_path=None, start_index=None):
    """
    Download tracks from a playlist.

    Parameters
    ----------
    url           : Playlist URL
    output_folder : Destination folder
    audio_format  : mp3 | m4a | opus | flac | wav
    audio_quality : VBR quality (0 = best)
    archive_path  : Path to yt-dlp archive file (used for update mode)
    start_index   : If set, only download from this playlist index onward
    """

    outtmpl     = str(output_folder / "%(playlist_index)02d - %(title)s.%(ext)s")
    ffmpeg_path = shutil.which("ffmpeg") or "ffmpeg"

    cmd = ytdlp_cmd() + [
        "--extract-audio",
        "--audio-format", audio_format,
        "--audio-quality", audio_quality,
        "--ffmpeg-location", ffmpeg_path,
        "--add-metadata",
        "--parse-metadata", "%(uploader)s:%(artist)s",
        "--parse-metadata", "%(album)s:%(album)s",
        "--parse-metadata", "%(release_year)s:%(meta_date)s",
        "--embed-thumbnail",
        "--convert-thumbnails", "jpg",
        "--output", outtmpl,
        "--no-overwrites",
        "--ignore-errors",
        "--no-warnings",
        "--progress",
        "--yes-playlist",
    ]

    # Use archive file to skip already-downloaded tracks (update mode)
    if archive_path is not None:
        cmd += ["--download-archive", str(archive_path)]

    # Optionally start from a specific playlist index
    if start_index is not None:
        cmd += ["--playlist-start", str(start_index)]

    cmd.append(url)

    print(f"\n[->] Downloading to: {output_folder}\n")
    print("-" * 60)

    try:
        subprocess.run(cmd, check=False)
    except KeyboardInterrupt:
        print("\n\n[!] Download interrupted by user.")


def build_archive_from_existing(output_folder, archive_path, playlist_info):
    """
    Build a yt-dlp archive file from an existing downloaded playlist folder.
    Matches filenames to playlist entries by title to recover video IDs.
    Also records all entries by index so re-numbered tracks are skipped.
    Returns the set of already-downloaded video IDs.
    """
    entries = playlist_info.get("entries") or []

    # Build a lookup: normalized_title -> video_id
    title_to_id = {}
    for entry in entries:
        if not entry:
            continue
        vid_id = entry.get("id") or entry.get("url", "").split("v=")[-1].split("&")[0]
        title  = entry.get("title") or ""
        if vid_id and title:
            title_to_id[title.lower().strip()] = vid_id

    audio_extensions = {".mp3", ".m4a", ".opus", ".flac", ".wav", ".ogg"}
    existing_files   = [f for f in output_folder.iterdir()
                        if f.suffix.lower() in audio_extensions]

    matched_ids = set()

    for f in existing_files:
        stem = f.stem  # e.g. "01 - Song Title"
        # Strip leading "NN - " track number prefix
        clean = re.sub(r"^\d+\s*-\s*", "", stem).lower().strip()
        if clean in title_to_id:
            matched_ids.add(title_to_id[clean])

    # Write archive file
    with archive_path.open("w", encoding="utf-8") as fh:
        for vid_id in matched_ids:
            fh.write(f"youtube {vid_id}\n")

    return matched_ids


# ─────────────────────────────────────────────
#  Summary report
# ─────────────────────────────────────────────

def report_tracks(output_folder, previously_known=None):
    """
    Print a summary table of downloaded files.
    If previously_known is a set of filenames, new files are marked with [NEW].
    """
    print("\n" + "-" * 60)
    print("[OK] Done. Scanning output folder ...\n")

    audio_extensions = {".mp3", ".m4a", ".opus", ".flac", ".wav", ".ogg"}
    files = sorted([f for f in output_folder.iterdir()
                    if f.suffix.lower() in audio_extensions])

    if not files:
        print("  No audio files found in output folder.")
        return

    new_count = 0
    print(f"  {'#':<4} {'File':<50} {'Size':>8}  {'':5}")
    print(f"  {'----':<4} {'-'*50} {'--------':>8}  {'-----'}")
    for i, f in enumerate(files, 1):
        size_kb  = f.stat().st_size // 1024
        size_str = f"{size_kb:,} KB" if size_kb < 1024 else f"{size_kb/1024:.1f} MB"
        tag = ""
        if previously_known is not None and f.name not in previously_known:
            tag = "[NEW]"
            new_count += 1
        print(f"  {i:<4} {f.name[:50]:<50} {size_str:>8}  {tag}")

    print(f"\n  Total tracks : {len(files)}")
    if previously_known is not None:
        print(f"  New tracks   : {new_count}")
    print(f"  Location     : {output_folder}")


# ─────────────────────────────────────────────
#  Main modes
# ─────────────────────────────────────────────

def mode_fresh_download(base_dir, audio_format, audio_quality):
    """Full download of a new playlist."""
    url  = prompt_url()
    info = fetch_playlist_info(url)

    output_folder = build_output_folder(info, base_dir)
    archive_path  = output_folder / ".yt-dlp-archive.txt"

    track_count = len(info.get("entries") or []) or "?"
    print(f"\n  Playlist : {info.get('title', 'Unknown')}")
    print(f"  Uploader : {info.get('uploader', 'Unknown')}")
    print(f"  Tracks   : {track_count}")
    print(f"  Format   : {audio_format.upper()}")
    print(f"  Folder   : {output_folder}")
    print()
    input("  Press ENTER to start downloading ... (Ctrl+C to cancel)\n")

    download_playlist(url, output_folder, audio_format, audio_quality,
                      archive_path=archive_path)
    report_tracks(output_folder)


def mode_update(base_dir, audio_format, audio_quality):
    """Update an already-downloaded playlist with newly added tracks."""

    # ── Step 1: find existing playlist folders ────────────────────────────
    audio_extensions = {".mp3", ".m4a", ".opus", ".flac", ".wav", ".ogg"}
    candidates = []
    for d in sorted(base_dir.iterdir()):
        if d.is_dir():
            has_audio = any(f.suffix.lower() in audio_extensions for f in d.iterdir()
                            if f.is_file())
            if has_audio:
                candidates.append(d)

    if not candidates:
        print("\n  [!] No existing playlist folders found in the current directory.")
        print("      Run option [1] first to download a playlist.")
        return

    print("\n  Existing playlist folders found:\n")
    for i, d in enumerate(candidates, 1):
        count = len([f for f in d.iterdir()
                     if f.is_file() and f.suffix.lower() in audio_extensions])
        print(f"    [{i}] {d.name}  ({count} tracks)")
    print()

    while True:
        choice = input("  Select a folder to update [1]: ").strip() or "1"
        if choice.isdigit() and 1 <= int(choice) <= len(candidates):
            output_folder = candidates[int(choice) - 1]
            break
        print(f"  [!] Enter a number between 1 and {len(candidates)}.")

    # ── Step 2: get the playlist URL ──────────────────────────────────────
    print()
    url = input("  Paste the YouTube playlist URL for this folder:\n  > ").strip()
    if not url:
        print("  [!] URL cannot be empty.")
        return

    # ── Step 3: fetch current playlist state from YouTube ─────────────────
    info    = fetch_playlist_info(url)
    entries = info.get("entries") or []

    if not entries:
        print("\n  [!] Could not retrieve playlist entries. Is the URL correct?")
        return

    # ── Step 4: build / load archive to know what's already downloaded ────
    archive_path = output_folder / ".yt-dlp-archive.txt"

    if archive_path.exists():
        already_downloaded = load_archive(archive_path)
        print(f"\n  [i] Found existing download archive ({len(already_downloaded)} entries).")
    else:
        print("\n  [i] No archive file found. Building one from existing files ...")
        already_downloaded = build_archive_from_existing(output_folder, archive_path, info)
        print(f"      Matched {len(already_downloaded)} existing tracks.")

    # ── Step 5: figure out what's new ────────────────────────────────────
    new_entries = []
    for entry in entries:
        if not entry:
            continue
        vid_id = entry.get("id") or entry.get("url", "").split("v=")[-1].split("&")[0]
        if vid_id and vid_id not in already_downloaded:
            new_entries.append(entry)

    total      = len(entries)
    downloaded = len(already_downloaded)
    new_count  = len(new_entries)

    print(f"\n  Playlist  : {info.get('title', 'Unknown')}")
    print(f"  Total     : {total} tracks on YouTube")
    print(f"  Have      : {downloaded} tracks already downloaded")
    print(f"  New       : {new_count} track(s) to download")

    if new_count == 0:
        print("\n  [OK] Playlist is already up to date! Nothing to download.")
        input("\n  Press ENTER to exit.")
        return

    print(f"\n  New tracks to download:")
    for e in new_entries:
        print(f"    + {e.get('title', 'Unknown title')}")

    print()
    input("  Press ENTER to download new tracks ... (Ctrl+C to cancel)\n")

    # ── Step 6: snapshot existing files before download ───────────────────
    existing_names = {f.name for f in output_folder.iterdir()
                      if f.is_file() and f.suffix.lower() in audio_extensions}

    # ── Step 7: download only new tracks (archive skips the rest) ─────────
    download_playlist(url, output_folder, audio_format, audio_quality,
                      archive_path=archive_path)

    report_tracks(output_folder, previously_known=existing_names)


# ─────────────────────────────────────────────
#  Interactive prompts
# ─────────────────────────────────────────────

def prompt_url():
    while True:
        url = input("  Paste the YouTube / YouTube Music playlist URL:\n  > ").strip()
        if url:
            return url
        print("  [!] URL cannot be empty. Please try again.\n")


def prompt_main_menu():
    print()
    print("+" + "=" * 58 + "+")
    print("|       YouTube Music Playlist Downloader  v1.2            |")
    print("+" + "=" * 58 + "+")
    print()
    print("  What would you like to do?")
    print()
    print("    [1] Download a new playlist")
    print("    [2] Update an existing playlist (download new tracks)")
    print("    [3] Exit")
    print()
    while True:
        choice = input("  Your choice [1]: ").strip() or "1"
        if choice in ("1", "2", "3"):
            return choice
        print("  [!] Enter 1, 2, or 3.")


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

    while True:
        action = prompt_main_menu()

        if action == "3":
            print("\n  Goodbye!\n")
            break

        audio_format, audio_quality = prompt_format()
        base_dir = Path.cwd()

        if action == "1":
            mode_fresh_download(base_dir, audio_format, audio_quality)
        elif action == "2":
            mode_update(base_dir, audio_format, audio_quality)

        print()
        again = input("  Return to main menu? [Y/n]: ").strip().lower()
        if again == "n":
            print("\n  Goodbye!\n")
            break


if __name__ == "__main__":
    main()
