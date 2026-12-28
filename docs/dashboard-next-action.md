# Próxima ação sugerida

Uma única indicação no rodapé do resumo de Bestiary, com o sprite habitual (e fallback gráfico da classe), nome, kills restantes, Charm Points base ao completar e atalho para o planejador existente. No celular, a área inteira é clicável e a seta mantém o acesso ao planejamento sem uma coluna de texto adicional. Não altera progresso, objetivos ou importações.

`GET /characters/{id}/hunt-planner/next-action` é autorizado pelo mesmo controle de propriedade dos demais endpoints. Retorna somente um alvo e um local de referência, ou uma razão sem alvo. Usa três leituras em lote (progresso, quests e catálogo), além da leitura do personagem na rota. Não consulta histórico de hunts, serviços externos ou o checklist enriquecido.

Prioriza criaturas iniciadas, depois menor quantidade restante, maior recompensa e nome/ID como desempate estável. Ignora completas, metas/recompensas inválidas e criaturas de evento. Só aceita locais de confiança alta/média com URL de referência e nível numérico compatível. Exclui eventos, world changes, duo/equipe, condições locais não confirmáveis e indicação para magos sem vocação compatível. Requisitos mapeados precisam estar desbloqueados no checklist do personagem, respeitando quests expandidas após uma conclusão antiga. Sem requisitos mapeados, não afirma que o acesso está liberado: o título orienta conferência no planejador. Não infere quests concluídas a partir de kills.

Ao completar uma criatura, trocar personagem, atualizar o progresso ou salvar acessos, busca uma nova sugestão. Respostas antigas não substituem o personagem atual. Sem nível, oferece editar o perfil; sem opção elegível, oferece o planejador. Falhas possuem uma repetição discreta. O planejador continua exibindo alternativas e as respectivas condições; a recomendação não garante rendimento ou segurança.

Verificação: limites, prioridade, acesso e isolamento por personagem, eventos e condições, ausência de referência/nível, queries somente de leitura; estados da interface, tecla/tab/toque, atualização de acessos e respostas atrasadas; fluxo real em banco sintético até o modal de planejamento, temas e limite de altura mobile preservado.
