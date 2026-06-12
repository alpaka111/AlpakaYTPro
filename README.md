# Alpaka Inc - YouTube Downloader Pro

Darmowa aplikacja GUI do pobierania filmow i playlist z YouTube z kolejka, historia, wyborem formatu i rozdzielczosci.

## Struktura projektu

- `app.py` - glowna aplikacja GUI
- `assets/icons/` - ikony aplikacji (`alpaka.icns`, `alpaka_1024.png`)
- `scripts/generate_icon_assets.py` - generator assetow ikon
- `build_app.sh` - build dla macOS
- `build_windows.bat` - build dla Windows
- `windows_version_info.txt` - metadane EXE dla Windows
- `.github/workflows/build-release.yml` - automatyczny build macOS i Windows
- `Makefile` - skroty komend

## Wymagania

- Python 3.10+
- `ffmpeg`

Na macOS:

```bash
brew install ffmpeg
```

## Instalacja

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uruchomienie

```bash
python app.py
```

Lub:

```bash
make run
```

## Funkcje

- backlog/kolejka pobieran
- historia pobran (`download_history.json`)
- formaty: `mp4`, `mkv`, `webm`, `mp3`, `wav`
- rozdzielczosci: `Best`, `2160p`, `1440p`, `1080p`, `720p`, `480p`
- audio bitrate: `128`, `192`, `256`, `320`
- napisy, miniaturki i playlisty

## Kompilacja

Zainstaluj narzedzia build:

```bash
pip install -r requirements-build.txt
```

Zbuduj plik wykonywalny:

```bash
./build_app.sh
```

Lub:

```bash
make build
```

Wynik:

- `dist/AlpakaYTPro.app`
- `dist/AlpakaYTPro-macOS.zip`

Build jest zwykly, bez obfuskacji kodu.

## Build dla Windows

Lokalny build `.exe` trzeba uruchomic na Windowsie.

Zainstaluj zaleznosci:

```bat
pip install -r requirements.txt
pip install -r requirements-build.txt
```

Uruchom build:

```bat
build_windows.bat
```

Wynik:

- `dist\AlpakaYTPro.exe`

Metadane EXE:

- firma: `Alpaka Inc`
- produkt: `Alpaka Inc - YouTube Downloader Pro`
- plik: `AlpakaYTPro.exe`
- wersja: `1.0.0`

## Build wszystkiego z Maca

Jesli pracujesz tylko na Macu, najwygodniej budowac:

- lokalnie: `macOS .app`
- przez GitHub Actions: `macOS .app.zip` i `Windows .exe`

Workflow:

1. wrzucasz projekt na GitHub
2. odpalasz workflow `Build Release Artifacts`
3. pobierasz artefakty z zakladki Actions

## Ikony i branding

- nazwa binarki: `AlpakaYTPro`
- bundle id: `pl.alpaka-inc.alpakaytpro`
- ikony: `assets/icons/alpaka.icns`, `assets/icons/alpaka.ico`

Regeneracja ikon:

```bash
make icons
```
