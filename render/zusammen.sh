#!/usr/bin/env bash
# Sammelt die Teil-Artefakte mehrerer Cloud-Läufe ein und baut daraus das
# scrollbare Video. Mehrere Läufe, weil ausgefallene Teile als eigene kleine
# Läufe nachgerendert werden (Workflow-Eingaben nur_von/nur_bis).
#
#   render/zusammen.sh <name> <lauf-id> [<lauf-id> ...]
#   z. B. render/zusammen.sh strecke 49116995908 49118888760 49118892881
#
# Ergebnis: web/<name>.mp4 (Schlüsselbild alle 5 Bilder) und
#           render/aus/<name>/kontaktbogen.png
set -euo pipefail
NAME="$1"; shift
HIER="$(cd "$(dirname "$0")" && pwd)"
ZIEL="$HIER/aus/$NAME"
rm -rf "$ZIEL"; mkdir -p "$ZIEL/bilder"
for ID in "$@"; do
  echo "Lauf $ID …"
  gh run download "$ID" --repo Flappes992/zackstudio-web -p 'teil-*' -D "$ZIEL/roh-$ID" >/dev/null
  find "$ZIEL/roh-$ID" -name 'b*.png' -exec cp -n {} "$ZIEL/bilder/" \;
done
N=$(ls "$ZIEL/bilder" | wc -l | tr -d ' ')
echo "$N Bilder"
# Lücken melden, bevor daraus ein ruckelndes Video wird
python3 - "$ZIEL/bilder" <<'PY'
import pathlib, sys
da = sorted(int(f.stem[1:]) for f in pathlib.Path(sys.argv[1]).glob('b*.png'))
fehlt = [i for i in range(da[0], da[-1] + 1) if i not in set(da)]
print("Bereich", da[0], "bis", da[-1], "- fehlend:", fehlt if fehlt else "keine")
PY
ffmpeg -v error -y -framerate 30 -pattern_type glob -i "$ZIEL/bilder/b*.png" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p \
  -x264-params "keyint=5:min-keyint=5:scenecut=0" -movflags +faststart -an "$HIER/../web/$NAME.mp4"
ffmpeg -v error -y -framerate 30 -pattern_type glob -i "$ZIEL/bilder/b*.png" \
  -vf "select='not(mod(n\,25))',scale=480:-1,tile=4x3" -frames:v 1 "$ZIEL/kontaktbogen.png"
ls -la "$HIER/../web/$NAME.mp4" "$ZIEL/kontaktbogen.png"
