# Guia de quests e identificação no Quest Log

Revisão inicial: 12/12/2026.

A página organiza o checklist em Recomendados, Em andamento e Todos. Recomendações consideram progresso registrado, dependências confirmadas e nível sugerido; não atribuem progresso por dedução. Categorias de hunts, bosses e qualidade de vida continuam disponíveis. Busca inclui nomes de missão e locais relacionados.

Pré-requisitos usam as relações já revisadas do catálogo, exibidas como uma árvore. Cada marco lista as hunts e os bosses para os quais contribui, com o estado completo dos requisitos: um marco isolado não declara o local liberado se faltarem outros. Custos, fases de mundo e cooldowns permanecem separados.

## Referências iniciais do Quest Log

| Linha do tracker | Entrada de conferência | Fonte |
| --- | --- | --- |
| Barbarian Test | The Ice Islands | https://tibia.gg/en/wiki/barbarian-test-quest |
| The Ice Islands | The Ice Islands | https://tibia.gg/en/wiki/the-ice-islands |
| Blood Brothers | Blood Brothers | https://tibia.gg/en/wiki/blood-brothers |
| The New Frontier | The New Frontier | https://tibia.gg/en/wiki/the-new-frontier |
| Threatened Dreams · Feyrist e Candia | Threatened Dreams | https://tibia.gg/en/wiki/threatened-dreams |
| The Ape City | The Ape City | https://tibia.gg/en/wiki/the-ape-city |
| Within the Tides | Within the Tides | https://tibia.gg/en/wiki/within-the-tides |
| The Inquisition | The Inquisition | https://tibia.gg/en/wiki/the-inquisition |

Os nomes de missão seguem as referências. As dicas são **resumos em português**, identificados como tal; não são transcrições literais dos textos de estado do cliente. Para as outras linhas, o guia informa que a referência específica ainda não foi cadastrada, sem usar automaticamente o nome do tracker como se fosse o nome no jogo.

O botão de copiar fornece o nome da entrada para consulta manual. O sistema não lê o cliente Tibia, não interpreta automaticamente screenshots e não altera o progresso ao consultar as referências. As marcações já existentes são preservadas; a estrutura de armazenamento não mudou.

O FAQ explica o uso e os limites. Novas referências podem ser incluídas em `backend/app/data/quest_log_references.json`, com fonte e marcos válidos; os testes verificam a relação com o catálogo e a independência do progresso pessoal.

## Monstros e bosses encontrados

As oito linhas iniciais também têm uma seleção de encontros revisados, em `backend/app/data/quest_encounters.json`. Cada card inclui Monstros e bosses, com grupos por trecho, filtros Percurso / Bosses / Condicionais, fonte e data da revisão. A busca da página encontra nomes das criaturas dessas listas.

A lista é independente dos locais que a quest libera: desbloquear uma hunt não significa encontrar todos os seus monstros durante a quest. As espécies são cadastradas explicitamente a partir da referência, sem inferência por kills, progresso pessoal ou respawns de outras quests.

Bosses de arenas e de outras linhas mantêm suas condições próprias. Aparições acionadas e encontros noturnos têm observações. Em Within the Tides, as penas podem ser emprestadas, portanto listar os bosses de origem não torna seus abates obrigatórios. Enraged Squirrel é mantida como um encontro real de The New Frontier mesmo sem entrada no catálogo de Bestiary do tracker.

Sprites usam os ativos do catálogo existente, sem consultas externas durante o carregamento do checklist; quando o ativo está ausente ou falha, há um ícone alternativo. A lista não é exaustiva nem uma indicação de que todos os encontros pertencem a um único respawn ou contam para o Bestiary / Bosstiary. Quests ainda não revisadas mostram essa situação explicitamente. A consulta não altera progresso.

### Acessos nas hunts sugeridas

As hunts com requisitos mapeados exibem cada etapa necessária, com indicação individual de acesso liberado, falta de conclusão ou progresso não informado. A referência de missão do Quest Log aparece quando revisada. O botão de cada etapa abre a quest correspondente para conferência e atualização. Condições de entrada continuam visíveis; locais sem requisitos mapeados não são tratados como liberados.
