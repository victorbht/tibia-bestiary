# Revisão das estratégias de combate · 29/12/2026

Auditoria do catálogo público inteiro: **320 referências**, sem consultar personagens ou hunts. O relatório reproduzível fica em `backend/app/data/boss_combat_audit.json`.

## O que mudou

Os detalhes passam a distinguir:

- **Mecânica descrita:** resumo em passos, alvos prioritários, imunidades, fases e alertas, conforme a referência indicada.
- **Combate direto:** a referência consultada descreve combate convencional sem puzzle ou fase adicional. Isso não é promessa de facilidade nem ausência de perigo; mecanismos de acesso continuam no checklist de quests.
- **Estratégia de referência:** há texto anterior útil, mas os detalhes de mecânica ainda não foram revisados.
- **Mecânica não verificada:** texto ausente, desconhecido ou apenas encaminhamento para uma quest. Nunca equivale a “não tem mecânica”.

Foram preparados **149 guias**, incluindo **90 com mecânicas** e **59 de combate direto**. Entre os casos: todas as salas de Timira; comandantes e Drume; espelhos de Scarlett; debate de Oberon; Lloyd e os demais encontros de Forgotten Knowledge; bosses da Secret Library; Magma Bubble; etapas do First Dragon; fases e objetos de Ferumbras Mortal Shell; Arbaziloth; lembretes dos encontros de Soul War e Rotten Blood.

Encontros complexos podem ter `scope: key_mechanics`: a interface informa que são lembretes das mecânicas principais, com link para o planejamento completo. Não são anunciados como walkthrough integral. Guias curtos não substituem a distribuição de funções, tempos, equipamento e condições da equipe.

**Limite atual:** 119 entradas ainda usam somente o texto anterior, e 52 não têm orientação útil na base publicada consultada. Permanecem explicitamente não verificadas; não foram preenchidas com mecânicas inventadas. A lista nominal no relatório permite continuar o levantamento sem perder as lacunas.

## Fontes e compatibilidade

`boss_combat_guides.json` contém resumos em português com URL e data por boss. Foram consultadas páginas de quests do TibiaGG e TibiaWiki BR; os textos anteriores do snapshot também foram avaliados. A atribuição das referências é preservada. Nenhum tradutor é chamado durante a consulta.

O campo aditivo `combat_guide` é entregue por `/bosses/{id}/details`, inclusive quando só há texto legado ou nenhuma informação. Os textos originais, resistências, drops, acesso, níveis, debate copiável de Oberon e progresso permanecem separados. A revisão não grava nada nos personagens.

## Manutenção

    PYTHONPATH=backend backend/.venv311/bin/python scripts/audit_boss_strategies.py --output backend/app/data/boss_combat_audit.json

Ao atualizar fontes ou adicionar bosses, executar a auditoria, revisar as pendências e testar o endpoint. O estado “combate direto” exige revisão explícita: não é deduzido automaticamente da ausência ou do tamanho da estratégia.

## Lote seguinte

Dez fichas antes sem orientação útil: The Percht Queen, The Mega Magmaoid, Raging Mage, Vladrukh e os seis bosses Asura. Incluem itens que removem invulnerabilidade, fases, alvos perigosos e condições de entrada. Vladrukh não recebe porcentagem inventada para a forma de gás; efeitos ainda não confirmados foram omitidos. Os requisitos da world change de Raging Mage seguem a referência atual, sem reutilizar os números antigos do patch de 2013.
