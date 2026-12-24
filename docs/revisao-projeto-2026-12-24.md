# Avaliação do Tibia Tracker — 24/12/2026

A principal oportunidade é integrar o planejamento do jogador, melhorar a qualidade das referências e tornar a operação mais previsível. O projeto já reúne muitos recursos; cada expansão deve reduzir o trabalho necessário para decidir o que fazer no jogo.

Revisão do repositório na versão `d4d45c07a215d5028bfb76d48d25ee395cca1ee1`, dos catálogos públicos, dos workflows, dos serviços Render e da documentação oficial dos provedores. Não foram consultadas fichas privadas ou cotações privadas de produção. As recomendações abaixo não alteram configurações, cobrança ou dados dos jogadores.

**Situação medida**

| Área | Evidência atual | Implicação |
|---|---|---|
| Bestiary e hunts | 839 criaturas; 397 hunts com fontes; 1 espécie sem nenhum local e 6 cobertas apenas por referências antigas | Revisar Jaracal e as seis referências; a prioridade geral passa a ser aprofundar a qualidade e as conexões |
| Mapa | 63/397 hunts com ponto de mapa vinculado, aproximadamente 16% | 334 hunts do catálogo ainda não têm ponto retornado por `map_point_for_spot`; isso mede pontos, não rotas completas |
| Quests | 75 registros, 332 marcos; requisitos vinculados a 143 spots e 119 nomes de bosses | Há uma base útil para recomendações orientadas por acesso, sem presumir conclusão |
| Encontros em quests | 18/75 quests com lista curada de encontros | Expandir conforme fontes e relevância; ausência não significa quest sem criaturas |
| Cosméticos | 27 recompensas na galeria; 5 com revisão inicial de materiais e custos | Expandir as outras 22 gradualmente; a cobertura dos 5 não torna todos os custos de acessos revisados |
| Itens | 1.310 equipamentos e 6.539 referências de itens | Padronizar atributos, relações e atualização antes de priorizar volume |
| Bosses | 316 snapshots de referência; estratégia disponível em 229; loot revisado em 311, com 5 indisponíveis | Os 87 sem estratégia precisam de pesquisa, não de retradução automática; campos existentes em português não têm pendências marcadas |
| Frontend | `main.tsx` com 4.551 linhas; bundle principal próximo de 0,93 MB; chunk do card próximo de 4,8 MB sem compressão | Separar domínios e reduzir os recursos do card. O card é carregado sob demanda, não constitui todo o carregamento inicial |
| Validação | Última entrega: 831 testes backend e 155 testes JavaScript; build/PWA e CI PostgreSQL concluídos | Base de regressão forte; completar testes automatizados dos fluxos visuais |
| CI | `test_boss_appearance.mjs` e `test_boss_eligibility.mjs` não constam na lista explícita do workflow | Dois testes executados localmente podem deixar de proteger deploys |
| Dependências frontend | `npm audit --omit=dev --json` reportou zero vulnerabilidades nesta consulta | Resultado limitado à base de avisos do npm e às dependências consultadas; não substitui análise do backend ou teste de segurança |
| Operação | Dois serviços Render Free não suspensos: endereço atual e endereço antigo; `/health` e página inicial responderam 200 | Revisar necessidade da duplicação e compatibilidade dos links antes de consolidar |

A falta de um ponto no mapa não implica que o nome da hunt ou sua fauna estejam errados. A falta de estratégia no snapshot também não comprova ausência de documentação em outras fontes.

**Prioridades técnicas e operacionais**

| Prioridade | Entrega | Motivo e evidência | Critério de conclusão |
|---|---|---|---|
| P0 | Backup operacional e restauração testada | Não identifiquei automação de backup/restore no repositório. O JSON atual não é um backup completo; o importador aceita um subconjunto da ficha | Cópia em destino privado, retenção definida e restauração validada em ambiente isolado; nenhum segredo em exportações de personagem |
| P0 | Explicar e ampliar a recuperação por personagem | `technical-sheet` exporta mais campos do que `SnapshotCharacter` restaura. Quests, cosméticos, metas e histórico não têm restauração integral nesse fluxo | Prévia que distingue restaurável/consulta; versão de formato; restore com contagens conferidas, sem sobrescrita silenciosa |
| P1 | Consolidar a infraestrutura gratuita | Dois serviços Free ativos; cotas de horas são compartilhadas pelo workspace | Definir serviço principal e compatibilidade de URLs/convites; confirmar consumo e configuração antes de suspender qualquer serviço |
| P1 | Falhas recuperáveis na interface e diagnóstico | Não encontrei Error Boundary global. O helper `api` não define timeout padrão. `/health` retorna apenas estado estático | Uma falha em um módulo não apaga toda a interface; timeout claro; repetição automática apenas de leituras seguras; diagnóstico com identificador de erro, sem tokens ou conteúdo privado |
| P1 | Completar CI e testes de navegação | Workflow usa lista manual de testes JS; verificações Playwright recentes são scripts locais temporários | Todo `scripts/test_*.mjs` relevante executado no CI; testes persistidos de importação, troca de personagem, privacidade, equipamentos, Mercado e cosméticos em mobile/claro/escuro |
| P1 | Carregamento gradual e menos consultas na entrada | `loadCharacterData` solicita dois dashboards e dois catálogos completos em paralelo; cada chamada autenticada consulta Supabase | Medir quantidade de requisições, bytes e latência; dashboard resumido e catálogos sob demanda, mantendo invalidação após alterações |
| P1 | Reduzir peso do card | Arte de vocação embutida no chunk do card; arquivo gerado tem cerca de 4,8 MB | Exportar apenas recursos necessários ao avatar escolhido; comparar bytes e tempo de PNG em celular; manter gênero, sprites e qualidade |
| P2 | Separar módulos e catálogos do código de interface | `main.tsx` concentra estado/rotas/telas; `hunt_planner.py` mistura grande volume de dados com lógica | Refatorar por domínio em etapas pequenas, preservando contratos; catálogos validados por schema e relações |
| P2 | Planejar migrações, proteção de endpoints caros e headers | Migrações e tarefas de manutenção rodam no startup; não identifiquei rate limiting geral; resposta HTML sem CSP, nosniff ou Referrer-Policy | Medir tempo de startup/consultas; migrações versionadas e recuperação; limites coerentes por operação; headers revisados com OCR, mapas e sprites funcionando |
| P2 | Atualizar documentação e indicadores administrativos | README/ONLINE ainda têm trechos com recursos já entregues como futuros e visibilidade antiga | Manual operacional atual; painel com cobertura dos catálogos, data da última revisão e integridade das relações |

O `/health` deve continuar barato. Se for criada uma checagem de prontidão do banco, deve ser separada, limitada por timeout e compatível com a política de deploy, para que uma falha externa breve não provoque ciclos de reinício.

A observação sobre autenticação não recomenda guardar permissões em cache sem controle: suspensão, exclusão da conta e revogação de acesso precisam continuar sendo respeitadas.

**Melhor próximo recurso: Minha jornada**

Uma página por personagem reunindo objetivos já cadastrados: criaturas favoritas, próximos estágios de bosses, weekly tasks, Paw and Fur, quests, cosméticos e equipamentos planejados. O dashboard mostraria apenas o objetivo principal e até três próximas ações; os detalhes ficariam nessa página.

Exemplo de ação útil: escolher um cosmético, verificar acesso pendente, identificar materiais negociáveis, abrir uma hunt já cadastrada onde também há criaturas favoritas e consultar o orçamento no mundo correto. Não presumir que o jogador precisa matar um boss se o troféu puder ser comprado.

Primeira entrega: reunir os objetivos existentes sem substituir sua persistência; permitir fixar um objetivo principal; mostrar passos pendentes e atalhos com o personagem explícito. Recomendações precisam declarar o critério: preferência do jogador, proximidade do Bestiary, acesso ou orçamento. Evitar uma pontuação única opaca.

Critérios: nenhum objetivo perdido; nenhuma mudança de personagem por efeito colateral; quests e posse continuam manuais; não surgem novas telas duplicando catálogos; o usuário consegue escolher uma próxima ação no mobile sem procurar em vários menus.

**Mercado: qualidade primeiro, análise e premium depois**

A oportunidade comercial mais forte é oferecer decisões melhores a partir de referências rastreáveis. Antes de alertas pagos ou previsões, medir a cobertura: por mundo e item, última observação, lados disponíveis, número de observações/autores, registros antigos e itens sem oferta. O painel deve deixar evidente quando a fonte não permite afirmar que existe volume para executar uma compra.

Proponho um fluxo de reporte de cotações incorretas com revisão administrativa e trilha de correção; separar falha de OCR de oscilação legítima. Não transformar uma votação simples em garantia de preço. Preservar autoria e horário exato de contribuições manuais; observações do sistema continuam com a precisão pública aproximada já definida.

Também convém unificar o contrato das referências de preço. Hoje equipamentos, cosméticos e imbuements usam serviços/políticas distintos. Uma API comum pode oferecer modos explícitos: compra imediata usa oferta de venda, venda imediata usa oferta de compra, e simulação histórica aceita referência rotulada. Isso não significa forçar o mesmo comportamento em todos os cálculos ou substituir hipóteses manuais do usuário.

Favoritos de ativos, preços-alvo, notificações, comparativos históricos avançados e radar de farm permanecem reservados ao backlog premium já acordado. Não há proposta de cobrar ou retirar recursos atuais nesta avaliação. O radar deve distinguir valor potencial do loot de profit efetivamente medido e aproveitar amostras pessoais existentes, sem inventar drop rate ou kills/h.

Critérios: nenhuma ausência de oferta vira preço zero; nenhuma referência histórica parece oferta atual; a mesma cotação conserva sua precisão e procedência em todas as ferramentas; cadastro/revisão continuam simples no mobile.

**Comunidade: temporadas, cooperação e acompanhamento**

Os desafios atuais aceitam kills válidas ou totais e durações de 24/72/168 horas. Há controle de ingresso, regra fixa, correções de transferência e identificação de variação manual. Próximos passos úteis: temporadas com histórico, desafios cooperativos, divisão por faixa de nível quando adequada, comparativo com rivais favoritos e acompanhamento de conquistas compartilhadas.

Antes de tornar a competição mais relevante, oferecer regras explícitas para a origem da pontuação: progresso autodeclarado ou somente importações de hunts. Hoje ajustes manuais podem compor o score, com `manual_delta` informado. Isso não equivale a verificação oficial do jogo; deixar o modo de cada desafio claro.

XP e Boss Points podem ser métricas futuras, com fontes, janela e tratamento de correções definidos. Profit deve continuar fora da competição principal enquanto depender de valores editáveis. Badges e molduras continuam pertencendo à conta, não ao personagem.

Uma etapa posterior pode permitir organizar grupos para quests/bosses com data, vagas e requisitos, aproveitando acesso, vocação, nível e Exp share. Iniciar com inscrição simples; não é necessário acrescentar chat para entregar o primeiro valor.

Critérios: sem pontuação retroativa por importação de baseline, sem duplicação por transferência, histórico de temporadas reproduzível e respeito à privacidade de personagens e atividades.

**Mapa e qualidade dos catálogos**

Priorizar coordenadas dos spots mais relevantes para os jogadores, sempre verificadas: entrada e andar inicial, acesso necessário, associação com a quest/boss e link entre o mapa e a ficha da hunt. Rotas internas são uma entrega posterior; um marcador não deve prometer uma rota completa.

Revisar Goblin Assassin, Goblin Leader, Goblin Scavenger, Quara Constrictor Scout, Quara Predator Scout e Salamander, que ainda dependem de referências antigas. Jaracal segue sem circuito confirmado. Nenhuma dessas lacunas autoriza inventar um respawn.

No painel de referências, registrar fonte, data de revisão e tipo de informação: fato documentado, estimativa ou ainda não conferido. Validadores devem identificar nomes sem correspondência, missões inexistentes, sprites ausentes e relações quebradas. Catálogos expandidos não devem alterar silenciosamente a interpretação dos registros antigos.

Para cosméticos, priorizar as 22 recompensas restantes conforme interesses reais, com materiais, alternativas de compra/farm, NPCs, taxas, tempos e dependências separados. Para bosses, pesquisar os 87 sem estratégia e os 5 sem referência de loot; as traduções dos campos já existentes estão completas no snapshot, o que não garante qualidade editorial perfeita.

**Sequência sugerida**

1. Recuperação e operação: backup testado, revisão dos dois serviços, CI completo, proteção contra tela quebrada e diagnóstico básico.
2. Velocidade e organização: consultas resumidas, carregamento sob demanda, card leve e separação gradual do frontend.
3. Minha jornada: integrar favoritos, missões, recompensas e planejamento de compra com três próximas ações claras.
4. Mercado confiável: cobertura por mundo, reporte/revisão de preços e contrato comum de referências.
5. Comunidade: regras de pontuação, temporadas e desafios cooperativos.
6. Expansões orientadas por cobertura: mapa, materiais de cosméticos, estratégias e referências pendentes.
7. Validar uso das análises antes de implementar permissões e cobrança premium no servidor.

Esforço relativo, sem promessa de prazo: completar a lista do CI, revisar textos e adicionar uma barreira de erro são entregas pequenas; otimizar o card, formalizar backup/restore e criar o painel de qualidade são entregas médias; Minha jornada, temporadas e refatoração ampla são entregas maiores, que devem ser divididas. Validar a configuração de produção pode alterar esses tamanhos.

As entregas devem ter métricas simples: tempo até o dashboard ficar utilizável, falhas por fluxo, cobertura recente do Mercado, objetivos iniciados/concluídos e participação nos desafios. Registrar eventos de produto de forma mínima e sem capturar hunts privadas ou conteúdo de formulários.

**Evidências principais**

- `scripts/audit_hunt_coverage.py`; `backend/app/services/world_map.py`; catálogos de quests, itens, cosméticos, estratégias e loot.
- `frontend/src/main.tsx:563` e `:970`: helper HTTP e carregamento do personagem.
- `frontend/src/CharacterShareCard.tsx:4`: importação inline da arte; tamanho confirmado no build atual.
- `backend/app/main.py:36` e `:121`: startup e health.
- `backend/app/api/characters.py:184`; `backend/app/api/online.py:336`: ficha técnica e schema de importação.
- `backend/app/api/challenges.py:25` e `:163`: métricas e contribuição manual.
- `.github/workflows/online-checks.yml:40`: lista explícita de testes JavaScript.
- `backend/app/services/market_prices.py:54`, `backend/app/services/cosmetic_planner.py:20` e `backend/app/api/market.py:98`: políticas de referência de preço.
- CI da versão revisada: execução 219, concluída com sucesso. Os 831/155 testes são os resultados da última entrega; não foram repetidos sem alterações nesta avaliação.

A checagem de HTTP foi pontual, com o serviço já acessível; não mede cold start, percentis de latência, capacidade de carga ou uma jornada autenticada real. Não foi executado pentest nem teste destrutivo. A ausência de automação de backup no repositório não prova ausência de uma cópia externa mantida pelo administrador.

**Referências de operação consultadas**

O Render Free hiberna após inatividade, usa armazenamento local efêmero e concede horas gratuitas compartilhadas por workspace. Dois serviços ativos podem disputar essa cota; consolidar serviços não elimina a hibernação. [Render — Free](https://render.com/docs/free).

No plano gratuito, o Supabase recomenda exportações regulares e backup fora da plataforma; exportar dados do personagem não substitui a recuperação do banco. [Supabase — Database Backups](https://supabase.com/docs/guides/platform/backups).

Checagens de saúde precisam representar a prontidão da aplicação e responder dentro dos limites do provedor. [Render — Health Checks](https://render.com/docs/health-checks).
