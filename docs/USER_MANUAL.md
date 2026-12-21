# KRISHNA AI Editor — User Manual
Version: 0.1 prototype | December 2026

## 1. What is Krishna?
Krishna is a developing local-first video editing tool for macOS and Windows. The current prototype trims video, renders a preview, records explicit approval and copies the approved video to a final file. It is not yet an autonomous AI editor.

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
- Failed render: inspect the FFmpeg error; use a supported input and valid time range. A partial output may remain; use a new filename for retry.
- Paths with spaces: put the entire path in quotes.

## 7. Privacy and cost
Current processing runs locally. Do not commit client footage, credentials or approval files to public GitHub. Use media you have permission to edit. Optional future Adobe integrations require separate Adobe licenses. Third-party tools have their own licenses.

## 8. Planned features — not available yet
Local AI planning, natural-language editing, automatic subtitles, multi-clip timelines, advanced VFX, Premiere Pro, After Effects, MCP, and a desktop interface. This manual will need updating as these features are implemented. macOS and Windows compatibility has not yet been verified by tests.

## 9. Support
Report reproducible issues through https://github.com/saigopal1242000/krishna-ai-editor/issues. Include OS, Python and FFmpeg versions, command and sanitized error output. Do not include private footage or secrets.
