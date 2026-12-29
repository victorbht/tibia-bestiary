# Conclusão explícita de quests

Os checkboxes confirmam marcos/acessos e salvam `in_progress`; o seletor que permitia marcar `completed` ficava dentro do painel de etapas. Isso deixava a conclusão difícil de encontrar mesmo com todos os marcos marcados.

Agora a ação **Concluir quest** fica imediatamente abaixo da barra de etapas, antes do guia e visível em todas as abas. Todas as etapas marcadas destacam a ação e explicam que falta confirmar a conclusão no jogo. Confirmar usa o mesmo PUT já existente com `status: completed`, que marca as etapas cadastradas e devolve o checklist atualizado. A interface só mostra **Concluída** após a confirmação do servidor; falhas mantêm o progresso e exibem o erro. O estado concluído possui uma indicação na lista. **Reabrir quest** preserva as etapas e volta a `in_progress`.

Não existe conclusão automática nem conversão em lote de registros antigos: alguns checklists cobrem apenas checkpoints da quest. Quem já marcou todas as etapas pode agora confirmar a conclusão explicitamente. Catálogos expandidos continuam respeitando as etapas salvas e as regras existentes de conclusão. Checklists repetíveis mantêm as ações **Conferir checklist / Reabrir checklist**, sem prometer encerramento definitivo.

O seletor de estado permanece para limpar o registro ou informar outros estados. Mantidos fonte, temas e botão com alvo de toque de 44px. Nenhuma tabela ou regra de recompensa foi alterada. Verificado com API real em banco sintético: todos os passos ainda em andamento, conclusão, erro de gravação sem conclusão falsa, persistência após recarga, reabertura sem perder etapas, isolamento por personagem e checklist repetível.
