# KRISHNA AI Editor — User Manual
Version: 0.1 prototype | December 2026

## 1. What is Krishna?
Krishna is a developing local-first video editing tool for macOS and Windows. The current prototype trims and merges footage, analyzes technical metadata and exposure, creates rule-based automatic previews, records explicit approval and copies the approved video to a final file. It is not yet an autonomous AI editor.

## 2. Requirements
- Python 3.10 or newer: https://www.python.org/downloads/
- FFmpeg with libx264 and AAC support: https://ffmpeg.org/download.html
- Enough disk space for source footage and outputs.
- Git is optional if you download the repository ZIP.
Adobe and paid AI services are not needed for the current prototype.

## 3. Installation
Download the repository using GitHub's Code > Download ZIP and extract it. Open Terminal on macOS or PowerShell on Windows in the extracted folder.
Check Python and FFmpeg:
```
python --version
ffmpeg -version
```
On macOS use python3 if python is unavailable; on Windows use py if necessary. Install in a virtual environment.

macOS:
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```
Windows PowerShell (no activation required):
```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
```
On Windows replace krishna in the examples with .venv\Scripts\krishna.exe if the command is not on PATH.

## 4. First video
Put a copy of your own video named input.mp4 in your working folder. Use a video at least 15 seconds long for this example.
```
krishna preview input.mp4 preview-v1.mp4 --start 5 --duration 10
```
Open preview-v1.mp4 in your video player. Check framing, audio and timing.

## 4a. Automatic editing workflow
Use copies of your own footage in a separate working folder. Check dependencies:
```
krishna doctor
krishna inspect clip1.mp4 clip2.mp4
krishna quality clip1.mp4
krishna scenes clip1.mp4
krishna rank clip1.mp4 clip2.mp4 --quality-aware
krishna auto-preview reel-v1.mp4 clip1.mp4 clip2.mp4 --duration 6 --shot-length 3 --quality-aware
```
For this example each clip should be at least three seconds long. Auto-preview defaults to portrait 1080p. It ranks footage using technical heuristics, not semantic AI, and uses one initial segment per clip. Exposure-aware ranking is optional. Review the result before approval.

Other commands:
```
krishna merge merged.mp4 clip1.mp4 clip2.mp4 --resolution 4k --orientation landscape --fps 30
krishna grade clip1.mp4 corrected.mp4
```
Merge supports 1080p, 2k (2560x1440), and 4k, landscape or portrait, and 24/25/30/50/60 fps. Audio is preserved by default; use --mute to omit it. Grade applies conservative brightness correction, not cinematic LUT matching. Every new preview needs its own approval.

## 5. Revisions and approval
If changes are needed, render another preview using a new filename:
```
krishna preview input.mp4 preview-v2.mp4 --start 2 --duration 8
```
Watch the new preview. Only if satisfied, approve that exact version:
```
krishna approve preview-v2.mp4 --confirm APPROVE
krishna export preview-v2.mp4 final.mp4
```
Approval records a SHA-256 digest of the preview. Changing its bytes invalidates approval. Export currently copies the approved preview, not a separate high-quality render. Existing output files are not overwritten. Keep original footage backed up and use distinct filenames.

## 6. Troubleshooting
- Command not found: check Python/FFmpeg installation and PATH, or use the virtual environment executable.
- Unknown encoder: install an FFmpeg build supporting libx264 and AAC.
- Output exists: choose a new filename.
- Approval required: review and approve the exact preview you intend to export.
- Failed render: inspect the FFmpeg error; use a supported input and valid time range. Check free disk space and output filesystem support for hard links. Temporary preview files are staged before publication.
- Paths with spaces: put the entire path in quotes.

## 7. Privacy and cost
Current processing runs locally. Do not commit client footage, credentials or approval files to public GitHub. Use media you have permission to edit. Optional future Adobe integrations require separate Adobe licenses. Third-party tools have their own licenses.

## 7a. Experimental desktop interface

From the repository folder, with Python and Tkinter available, run:
```sh
python krishna_gui.py
```
Import footage and optionally a reference video, enter preview duration, then generate a new MP4. Watch it in the local player before approving the exact preview and exporting. Save project creates a new JSON file containing source paths, reference path and duration; Open project restores these settings, not an approved preview. Keep media in its original location. Changes to footage, reference or duration require a new preview. GUI interaction has not yet been verified on installed macOS or Windows systems.

## 8. Planned features — not available yet
Local AI planning, natural-language editing, automatic subtitles, editable professional timelines, advanced VFX, Premiere Pro, After Effects, MCP, and a professional editable desktop timeline. An experimental desktop interface exists as described above. This manual will need updating as these features are implemented. Basic macOS and Windows CI tests have passed; actual rendering on those operating systems and fresh installations still need verification. Linux CI exercises synthetic media rendering.

## 9. Support
Report reproducible issues through https://github.com/saigopal1242000/krishna-ai-editor/issues. Include OS, Python and FFmpeg versions, command and sanitized error output. Do not include private footage or secrets.
