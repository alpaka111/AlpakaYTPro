#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

APP_ENTRY="app.py"
BUILD_DIR="$ROOT_DIR/build"
DIST_DIR="$ROOT_DIR/dist"
ICON_ICNS="$ROOT_DIR/assets/icons/alpaka.icns"
APP_NAME="AlpakaYTPro"
APP_BUNDLE="$DIST_DIR/${APP_NAME}.app"
ZIP_PATH="$DIST_DIR/${APP_NAME}-macOS.zip"

if ! command -v pyinstaller >/dev/null 2>&1; then
  echo "Brak pyinstaller. Zainstaluj: pip install -r requirements-build.txt"
  exit 1
fi

rm -rf "$BUILD_DIR" "$DIST_DIR"

if [ ! -f "$ICON_ICNS" ]; then
  echo "[1/4] Generating icon assets..."
  python3 "$ROOT_DIR/scripts/generate_icon_assets.py"
else
  echo "[1/4] Icon assets ready."
fi

echo "[2/4] Building macOS app bundle..."
pyinstaller \
  --noconfirm \
  --clean \
  --windowed \
  --onedir \
  --name "$APP_NAME" \
  --icon "$ICON_ICNS" \
  --osx-bundle-identifier "pl.alpaka-inc.alpakaytpro" \
  "$APP_ENTRY"

echo "[3/4] Packaging app bundle..."
/usr/bin/ditto -c -k --sequesterRsrc --keepParent "$APP_BUNDLE" "$ZIP_PATH"

echo "[4/4] Done."
echo "APP: $APP_BUNDLE"
echo "ZIP: $ZIP_PATH"
