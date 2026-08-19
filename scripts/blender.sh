#!/usr/bin/env bash
# Call the user's real Blender headlessly. Set BLENDER_BIN to override autodetect.
#
#   scripts/blender.sh --background --python scripts/foo.py -- ARGS
#
# In the python script, read your args with:
#   import sys; argv = sys.argv[sys.argv.index("--")+1:]
set -euo pipefail

if [[ -n "${BLENDER_BIN:-}" ]]; then
  BLENDER="$BLENDER_BIN"
else
  BLENDER="$(command -v blender || true)"
  for c in \
    "/Applications/Blender.app/Contents/MacOS/Blender" \
    "/usr/local/bin/blender" \
    "/snap/bin/blender" \
    "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" \
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"; do
    [[ -n "$BLENDER" ]] && break
    [[ -x "$c" ]] && BLENDER="$c"
  done
fi

if [[ -z "$BLENDER" || ! -x "$BLENDER" ]]; then
  echo "Blender not found. Set BLENDER_BIN=/path/to/blender and retry." >&2
  exit 1
fi

echo "using: $BLENDER  ($("$BLENDER" --version 2>/dev/null | head -1))" >&2
exec "$BLENDER" "$@"
