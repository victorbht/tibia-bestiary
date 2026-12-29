# Quests e caminhos de bosses · revisão de 29/12/2026

O catálogo agora explica como começar e o percurso até Timira, Drume, Grand Master Oberon e Scarlett Etzel. Os detalhes do boss têm atalhos para as quests vinculadas, mesmo quando o acesso já está confirmado. A busca também encontra pontos do percurso, como Dazed Leaf Golem.

- **Falcon:** entrada noturna, barreiras do castelo, subsolo e investigação são conceitos distintos. The New Frontier é apenas uma alternativa de atalho.
- **Cobra:** a entrada da fortaleza não libera seus setores nem Scarlett. Não é necessário concluir Grave Danger para liberar Scarlett.
- **Lion:** a viagem a Bounac e o castelo antecedem Drume; as investigações dos Falcons e Cobras entram depois de Fugue.
- **Timira:** The Lost Brother antecede Marapur; Coastal Concerns exige 300 abates combinados, com relato a Nilavarna. As outras linhas da história não são exigidas para o primeiro acesso à boss.

Novos checklists: **Primal Ordeal** (viagem, tarefas, Magma Bubble, Hazard System) e **The First Dragon** (provas independentes e batalha final, com condição de evento). Gnomprona usa apenas a etapa de viagem para as hunts; Within the Tides é vinculado aos bosses posteriores. A cripta dos Crypt Warriors foi ligada ao marco já existente de Galthen and the Lost Queen, com autorização de Kesar, e não ao simples desembarque em Bounac.

Fontes por entrada em `quest_boss_routes.json`, `quest_briefs.json` e `quest_log_references.json`: TibiaGG e TibiaWiki BR. São resumos de orientação, não transcrições do Quest Log. Cooldowns, eventos, ciclo de dia/noite, Hazard e portas internas continuam sujeitos à verificação no jogo.

## Compatibilidade

As chaves antigas de Oberon, Scarlett, Drume e Timira permanecem válidas. Não há alteração automática de registros, vitórias, kills ou quests de outros personagens. Novos marcos de entrada não são presumidos a partir de uma conclusão antiga: a leitura preserva as etapas efetivamente salvas, sem reescrever o banco. Os acessos antigos aos bosses continuam confirmados; novas etapas podem deixar o checklist geral em andamento até serem conferidas e concluídas pelo usuário.

## Validação

Testes cobrem entrada versus boss, pré-requisitos de Gnomprona, evento, cripta, compatibilidade de conclusões antigas sem escrita durante a leitura, busca por referências do percurso e navegação em telas pequenas com temas claro e escuro.
