#!/bin/bash
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
printf '\nConsultas do Market · experimental\n\n1) Calibrar os dois pontos\n2) Consultar TC, Gold Token e Silver Token\n3) Ver o plano sem controlar o jogo\n\n'
read -r -p 'Opção: ' choice
case "$choice" in
  1) action=calibrate ;;
  2) action=run ;;
  3) action=plan ;;
  *) printf 'Opção inválida.\n'; exit 2 ;;
esac
python3 "$SCRIPT_DIR/client.py" "$action" --world Deslumbra --limit 3
result=$?
printf '\n'
read -r -p 'Pressione Enter para fechar.'
exit "$result"
