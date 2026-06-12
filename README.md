# Alpaka Inc - YouTube Downloader Pro

AlpakaYTPro is a free desktop GUI application for downloading YouTube videos and playlists with queue management, history tracking, format selection, and a polished dark desktop interface.

## Features

- Video and playlist downloads
- Queue management with saved queue state
- Download history
- Format selection: `mp4`, `mkv`, `webm`, `mp3`, `wav`
- Resolution selection: `Best`, `2160p`, `1440p`, `1080p`, `720p`, `480p`
- Audio bitrate selection: `128`, `192`, `256`, `320`
- Optional subtitle download
- Optional thumbnail download
- Playlist mode
- Dark desktop-style UI

## Project Structure

- `app.py` - main desktop application
- `assets/icons/` - app icons (`alpaka.icns`, `alpaka.ico`, `alpaka_1024.png`)
- `scripts/generate_icon_assets.py` - icon asset generator
- `build_app.sh` - macOS build script
- `build_windows.bat` - Windows build script
- `windows_version_info.txt` - Windows EXE metadata
- `.github/workflows/build-release.yml` - GitHub Actions workflow for macOS and Windows builds
- `Makefile` - helper commands

## Requirements

- Python 3.10 or newer
- `ffmpeg`

On macOS:

```bash
brew install ffmpeg
```

On Windows:

- Install `ffmpeg` and make sure it is available in `PATH`

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the App

```bash
python app.py
```

Or:

```bash
make run
```

## Build on macOS

Install build dependencies:

```bash
pip install -r requirements-build.txt
```

Build the macOS app bundle:

```bash
./build_app.sh
```

Or:

```bash
make build
```

Build output:

- `dist/AlpakaYTPro.app`
- `dist/AlpakaYTPro-macOS.zip`

## Build on Windows

Install dependencies:

```bat
pip install -r requirements.txt
pip install -r requirements-build.txt
```

Build the Windows executable:

```bat
build_windows.bat
```

Build output:

- `dist\AlpakaYTPro.exe`

Windows executable metadata:

- Company: `Alpaka Inc`
- Product: `Alpaka Inc - YouTube Downloader Pro`
- Filename: `AlpakaYTPro.exe`
- Version: `1.0.0`

## Build Everything from macOS

If you work only on macOS, the recommended workflow is:

- build the macOS app locally
- build the Windows `.exe` through GitHub Actions

Steps:

1. Push the project to GitHub
2. Open the `Actions` tab
3. Run the `Build Release Artifacts` workflow manually, or let it run automatically on push
4. Download the build artifacts from the workflow run

Artifacts produced by GitHub Actions:

- macOS app archive
- Windows executable

## Branding

- App name: `AlpakaYTPro`
- Bundle identifier: `pl.alpaka-inc.alpakaytpro`
- macOS icon: `assets/icons/alpaka.icns`
- Windows icon: `assets/icons/alpaka.ico`

Regenerate icon assets:

```bash
make icons
```

## Notes

- Queue state is stored locally in `download_queue.json`
- Download history is stored locally in `download_history.json`
- These runtime files are ignored by Git and are not required in the repository
