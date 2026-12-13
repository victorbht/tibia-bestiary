# Identidade, badges e molduras da conta

Badges e molduras usam o mesmo progresso consolidado do usuário. Repetições de espécies, quests e marcos entre personagens não duplicam a conquista. Streak continua usando a melhor sequência de um personagem, sem somar dias de personagens diferentes. Molduras equipadas pertencem à conta e aparecem no avatar do usuário da comunidade.

AccountAppearance tem chave única por owner_id, seleção de moldura e consentimento para exibição pública de badges. GET/PATCH /online/appearance operam somente sobre a conta autenticada, sem aceitar owner_id do cliente. Os antigos endpoints de moldura por personagem permanecem como compatibilidade e verificam propriedade, mas atualizam a seleção da conta.

Leitura inicial reaproveita a moldura antiga válida do main; na falta dele, a primeira seleção por ID. Não modifica registros em leituras. Ao salvar uma seleção ou remoção, a preferência da conta passa a prevalecer. Configurações antigas de badges por personagem não ampliam automaticamente a exibição pública: a nova preferência inicia desativada e informa que agrega conquistas inclusive de personagens privados. O antigo endpoint não permite ativar compartilhamento com texto de interface desatualizado; desativá-lo continua possível.

Ao ativar, somente as badges desbloqueadas são expostas, sem métricas brutas, owner_id, nomes ou fichas de personagens privados. Personagens privados permanecem fora da comunidade. A exclusão da conta remove a nova preferência. Correções podem bloquear novamente badges e molduras. As conquistas atuais são calculadas a partir dos registros do tracker; não existe um livro imutável de conquistas.
