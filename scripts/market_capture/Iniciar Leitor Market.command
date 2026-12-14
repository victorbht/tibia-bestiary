#!/bin/bash
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/watch.py" "$@"
result=$?
if [ "$result" -ne 0 ]; then
  read -r -p "Pressione Enter para fechar."
fi
exit "$result"
