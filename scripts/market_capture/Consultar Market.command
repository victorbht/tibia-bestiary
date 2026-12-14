#!/bin/bash
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/launcher.py"
result=$?
printf '\n'
read -r -p 'Pressione Enter para fechar.'
exit "$result"
