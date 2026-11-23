#!/usr/bin/env bash
# update-export.sh — verwerkt een nieuwe export van Job (Claude Design) in deze repository.
#
# Gebruik:  ./update-export.sh pad/naar/export.zip
#
# Wat het doet:
#  1. pakt de zip uit in een tijdelijke map
#  2. vervangt design/ en assets/ door de nieuwe versie (en niets anders)
#  3. draait python3 build.py om te controleren dat alles bouwt
#  4. toont wat er veranderd is; committen en pushen doe je daarna zelf
set -euo pipefail

ZIP="${1:-}"
if [[ -z "$ZIP" || ! -f "$ZIP" ]]; then
  echo "Gebruik: $0 pad/naar/export.zip" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "→ Uitpakken van $ZIP"
unzip -q "$ZIP" -d "$TMP"

# De zip kan de bestanden direct of in één submap bevatten: zoek de map met design/project/
SRC="$(dirname "$(dirname "$(find "$TMP" -type d -path '*/design/project' | head -n 1)")")"
if [[ ! -d "$SRC/design/project" || ! -d "$SRC/assets" ]]; then
  echo "Fout: geen design/project/ en assets/ gevonden in de zip." >&2
  exit 1
fi

echo "→ design/ en assets/ vervangen"
rm -rf "$ROOT/design" "$ROOT/assets"
cp -R "$SRC/design" "$ROOT/design"
cp -R "$SRC/assets" "$ROOT/assets"
find "$ROOT/design" "$ROOT/assets" -name .DS_Store -delete

# Als Job een aangepaste CLAUDE.md of LEESMIJ.md meestuurt: niet overschrijven, wel melden
for f in CLAUDE.md LEESMIJ.md; do
  if [[ -f "$SRC/$f" ]] && ! cmp -s "$SRC/$f" "$ROOT/$f"; then
    echo "  Let op: de export bevat een andere $f. Niet overgenomen; vergelijk zelf met: diff \"$SRC/$f\" \"$ROOT/$f\""
  fi
done

echo "→ Build draaien"
cd "$ROOT"
python3 build.py

echo
echo "→ Wijzigingen:"
git status --short design assets | head -n 40 || true
echo
echo "Controleer de site lokaal:  python3 -m http.server 8000 --directory site"
echo "Daarna:  git add design assets && git commit -m \"Nieuwe export van Claude Design\" && git push"
