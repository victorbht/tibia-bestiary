#!/bin/bash
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
printf '\nConsultas do Market · experimental\n\n1) Calibrar os dois pontos\n2) Consultar TC, Gold Token e Silver Token\n3) Ver o plano sem controlar o jogo\n4) Diagnosticar a leitura do Market\n5) Configurar envio automático\n6) Ler e enviar capturas continuamente\n7) Rodar 10 itens de imbuement\n8) Rodar 10 itens de weekly tasks\n9) Rodar 20 materiais (weekly + imbue)\n\n'
read -r -p 'Opção: ' choice
case "$choice" in
  1) action=calibrate ;;
  2) action=run ;;
  3) action=plan ;;
  4) action=diagnose ;;
  5) action=configure ;;
  6) action=watch ;;
  7) action=imbuement ;;
  8) action=weekly_task ;;
  9) action=materials ;;
  *) printf 'Opção inválida.\n'; exit 2 ;;
esac
case "$action" in
  configure) python3 "$SCRIPT_DIR/configure.py" --world Deslumbra ;;
  watch) python3 "$SCRIPT_DIR/watch.py" --world Deslumbra --apply ;;
  imbuement|weekly_task) python3 "$SCRIPT_DIR/material_workflow.py" --world Deslumbra --group "$action" --limit 10 ;;
  materials) python3 "$SCRIPT_DIR/material_workflow.py" --world Deslumbra --group all --limit 20 --max-minutes 10 ;;
  run) python3 "$SCRIPT_DIR/workflow.py" --world Deslumbra --limit 3 ;;
  *) python3 "$SCRIPT_DIR/client.py" "$action" --world Deslumbra --limit 3 ;;
esac
result=$?
printf '\n'
read -r -p 'Pressione Enter para fechar.'
exit "$result"
