# Próximas implementações

## Temas de aparência

Solicitado e implementado em 28/11/2026.

- Permitir escolher entre claro, escuro e conforme o sistema.
- Preferência salva no navegador, reaplicada antes da renderização e sincronizada entre abas.
- No modo conforme o sistema, acompanhar mudanças de aparência do dispositivo.
- Adequar todas as telas, modais, tabelas, formulários, gráficos, badges e animações.
- Revisar cores das fontes, ícones, bordas e fundos, garantindo contraste e legibilidade nos dois temas.
- Evitar flashes do tema incorreto ao carregar a página.

## Ferramentas e comunidade — dezembro de 2026

Entregues nesta etapa: drops por criatura cruzados com as tags de uso existentes, Rashid do dia no Dashboard (troca no server save), calculadora de compatibilidade de níveis para share de XP.

Próximas etapas propostas:

- Expandir o catálogo de quests e acessos por personagem para mais spots e bosses verificados.
- PWA entregue: instalação pelo navegador, instruções no FAQ, Exp share e stamina offline; dados da conta e hunts continuam online. Atualizações aplicadas após confirmação do usuário.
- Animus Mastery entregue: registro manual por personagem/criatura, indicadores e filtros no Bestiary, resumo no Dashboard, JSON e comparação pública. Bônus independente dos kills: 2% + 0,1 ponto percentual por 10 criaturas, limitado a 4% com 200; somente nas dominadas. Fonte: https://www.tibia.com/news/?id=7944&subtopic=newsarchive.
- Mapa interativo beta entregue: navegação independente por 16 andares, zoom, busca, camadas, coordenadas compartilháveis e integração com hunts/checklist. Primeira cobertura: 22 pontos (14 cidades/regiões e 8 entradas), com 13 hunts de referências válidas vinculadas. Demais hunts sem coordenadas verificadas não recebem marcadores. Base TibiaMaps, com licenças e revisão de coordenadas identificadas.
- Desafios a partir do comparativo, resumo semanal, personagens favoritos e compartilhamento de conquistas.

### Referência comunitária para quests e acessos

Referência fornecida pelo usuário, consultada em 05/12/2026:
[Most Important Quests: Access, Quality of Life (QoL) and Bosses — Megalist, por ProfMozz](https://www.reddit.com/r/TibiaMMO/comments/1ncwctm/most_important_quests_access_quality_of_life_qol/).
O autor informa atualização em 13/07/2026. A lista comunitária ajuda a selecionar e priorizar quests; não substitui a verificação dos requisitos e missões nas fontes específicas de cada quest.

Diretrizes para implementação:

- Categorias: acesso a hunts, qualidade de vida e bosses; permitir mais de uma categoria.
- Separar nível obrigatório de nível recomendado; uma estimativa não deve bloquear o personagem como se fosse uma porta de level.
- Acompanhar o marco que libera o acesso separadamente da conclusão da quest inteira.
- Representar dependências entre missões e escolhas de caminhos (por exemplo, facções dos djinns), sem marcar os dois caminhos automaticamente.
- Registrar a fonte e a data da revisão de cada requisito. Dado ainda não verificado deve aparecer como tal.
- Cada personagem mantém seu próprio checklist; não inferir acesso ou conclusão a partir de kills.
- Priorizar quests relacionadas aos spots já cadastrados e necessidades do personagem. Filtrar hunts por acesso liberado, pendente ou ainda não informado.
- Antes de cadastrar requisitos, conferir o destino e a missão exata: uma quest pode liberar diferentes áreas em etapas distintas.

### Checklist inicial entregue — 05/12/2026

- Página Hunts e tarefas → Quests e acessos: 13 quests e 23 marcos de acesso, organizados em hunts, bosses e qualidade de vida.
- Progresso manual por personagem, distinguindo acesso liberado, quest concluída e dados ainda não informados; facções dos djinns mutuamente exclusivas.
- Integrações com o resumo do Dashboard, Rashid e acessos mapeados do planejador e dos bosses. Filtro de acesso aplicado às opções retornadas pela consulta do planejador (até 40).
- Referências por quest, nível obrigatório separado do recomendado e dependências para conferência. Destinos sem mapeamento permanecem identificados como não mapeados.
- Requisitos de entrada não substituem custos, cooldowns ou condições específicas de cada rota.

### Expansão de acessos — 05/12/2026

- Dream Courts: portais das Courts, Carnivora’s Rocks, passagem da Cellar, Buried Cathedral, Faceless Bane e Dream Labyrinth. Os spots das Courts abrangem setores do labirinto, portanto a liberação dos portais não confirma toda a rota.
- Order of the Falcon (somente a investigação de The Secret Library) e Order of the Cobra (somente a etapa de Grave Danger): acesso aos bosses separado da conclusão da investigação.
- Order of the Lion: castelo e Drume separados; o acesso registrado a Drume também confere as investigações dos Falcons e Cobras.
- Catálogo com 17 registros de quests/etapas e 35 marcos; nenhuma alteração automática no preenchimento anterior dos personagens.

### Ilhas e acessos iniciais/intermediários — 05/12/2026

- Shattered Isles: Meriana, Laguna Islands, Nargor, viagem a Goroma e barreira vulcânica, ligados a sete spots existentes. Taverna de Nargor e Forbidden Islands não são inferidas.
- A Pirate’s Tail: Rascacoon/Exotic Cave, Tentugly e The Wreckoning separados; integração com Tentugly’s Head e Ratmiral Blackwhiskers. Pontos das raids e Trust Points são requisitos distintos.
- Yalahar: viagem inicial e rotas marítimas opcionais registradas separadamente; mínimo 80 da fase final não é aplicado à viagem. Setores com portas internas ainda não verificadas permanecem sem mapeamento.
- Total: 21 registros de quests/etapas e 45 marcos, preservando o preenchimento anterior.

### Cultos, portais e Heart of Destruction — 05/12/2026

- Cults of Tibia: entradas de Carlin, Barkless, Misguided, Minotaur Cults e Caverna Exanima, com The False God separado da hunt. Feyrist não é imposto como requisito de entrada de todos os cultos.
- Forgotten Knowledge: portais Energy, Death e Holy ligados a três spots existentes; caminho de Lady Tenebris e mecanismo de Lloyd separados. Earth Portal é apenas um atalho opcional e não bloqueia a rota de Outlaw Camp para Desecrated Glade.
- Heart of Destruction: três vortices e progressão do hub registrados; fauna regular de Otherworld sem exigência de conclusão. World Devourer permanece sem indicador de acesso permanente, pois depende das cinco cargas. Abertura do vortex, puzzles repetíveis e cooldowns não são medidos pelo checklist.
- Catálogo com 24 quests/etapas e 61 marcos; registros anteriores preservados.

### Exploração, Grimvale e Rathleton — 05/12/2026

- Explorer Society: Novice, expedição de Calassa e duas pontes astrais separados. Entrar na sociedade não marca as expedições nem a viagem a Yalahar.
- Grimvale: Last Sanctum, cinco líderes, atalho Edron–Cormaya, Lion Ring, viagem a Oskayaat e Fog Portal separados. Nenhum atalho é imposto às cavernas convencionais; Weretigers permanece sem mapeamento completo.
- Rathleton: Commoner para Catacombs e Citizen para Glooth Bandits/Lower Glooth Factory South. O rank não confirma rotação atual, e votos gastos não são tratados como saldo de pontos. Oramond West não recebe requisito de rank.
- Catálogo com 27 quests/etapas e 73 marcos; registros anteriores preservados.

### Zao, Krailos e Kilmaresh — 05/12/2026

- The New Frontier: marco específico de Muggy Plains/Zalamon separado da viagem à superfície de Zao.
- Children of the Revolution: Phantom Army libera as tasks posteriores; conclusão não marca tarefas repetíveis. Wrath of the Emperor recebe o marco da primeira entrega de Zzuppliezz e a referência de dependência de Children. Registros existentes permanecem intactos.
- Hungry New World: depot/banco/treinadores de Krailos sem impor a missão às hunts da região; o registro não representa a coleção inteira de quests de Krailos.
- Kilmaresh: máscaras, Wanted e barcos separados; Sister Hetai confere também o caminho das portas seladas. Nenhum requisito da quest é aplicado às hunts de superfície.
- Total: 30 quests/etapas e 80 marcos.

### Iksupan e Marapur — 05/12/2026

- Galthen and the City of Gold: entrada de Iksupan/Ahau separada do ritual e do Monumental Gate/Mitmah Vanguard. Registro limitado às partes I e II, sem impor Lost Queen/Order of the Lion ao acesso inicial.
- Within the Tides: viagem a Marapur separada de Coastal Concerns/Timira; a tarefa de 300 criaturas continua manual e não é inferida de hunts.
- Iksupan: Cursed Ape removido da fauna de respawn regular e explicado como criatura do ritual de Sacred Waters; nenhuma kill ou progresso de personagem é alterado.
- Total: 32 quests/etapas e 85 marcos.

### Inquisition e Ferumbras’ Ascension — 05/12/2026

- Inquisition: entrada de Demon Forge e liberações sequenciais das alas; comprar bênçãos com Henricus é um marco separado. Kills não confirmam o uso dos teleportes de saída. Ungreez fica sem indicador permanente porque reportar a missão fecha a sala.
- Ferumbras’ Ascension: entrada, sete rotas dos selos, entrega das sete peças da Godbreaker e Halls of Ascension separados. A Teleportation Rod, e não apenas o abate, confirma o envio das peças.
- Ferumbras Mortal Shell integrado à batalha final; Ferumbras da invasão permanece sem esse requisito. Puzzles, cooldowns e condições de cada visita não são acompanhados em tempo real.
- Total: 34 quests/etapas e 102 marcos.

### Expansão de Forgotten Knowledge — 05/12/2026

- Ice e Fire Portals separados dos caminhos de Melting Frozen Horror e Soul of Dragonking Zyrtarch. Fire explicita o requisito de The New Frontier e a missão de Ivalisse.
- The Enraged Thorn Knight pode ser acessado por Outlaw Camp sem impor Earth Portal; The Time Guardian confere Holy Portal e a rota da Time Machine.
- The Last Lore Keeper requer a confirmação das seis vitórias, separada de abrir portais ou liberar os caminhos. Não há inferência por hunts nem marcação de vitórias a partir dos acessos.
- Registros anteriores em andamento conservam seus marcos; uma quest declarada concluída cobre a expansão de seus marcos.
- Total: 34 quests/etapas e 109 marcos.

### Expansão de Cults of Tibia — 05/12/2026

- Caminhos de Ravenous Hunger, The Souldespoiler, The Unarmored Voidborn, The Sandking e Essence of Malice separados das hunts regulares.
- Patron of the Arts/Denominator registrado sem inventar uma luta de boss.
- The Source of Corruption depende da confirmação das vitórias e relatos, além da etapa de Arts; liberar as salas não confirma vitórias.
- Marcos anteriores em andamento preservados; conclusão explícita da quest cobre os novos marcos.
- Total: 34 quests/etapas e 116 marcos.

### Dream Scar e The Nightmare Beast — 05/12/2026

- The Seven Keys separado da simples entrada no Dream Labyrinth. Arena exige o percurso completo e registro de participação com Shirtalis ou Farhilorn.
- Plagueroot, Malofur Mangrinder, Maxxenius, Alptramun e Izcandar the Banished recebem indicadores de acesso; esses indicadores não informam qual boss está ativo no server save.
- The Nightmare Beast exige a confirmação de cinco vitórias, podendo repetir o mesmo boss. Acesso à arena não é tratado como vitória.
- Registros anteriores preservados. Total: 34 quests/etapas e 119 marcos.

### Lacunas do checklist de acessos — 05/12/2026

- Incluídas Sea Serpent, Beregar/Royal Rescue, Liquid Black, White Raven, Lion’s Rock, Lost Brother e Pits of Inferno.
- Adicionadas Secret Library, Grave Danger e Galthen and the Lost Queen como registros próprios, preservando as subquests já existentes.
- Expandidas Forbidden Islands/Ferumbras Citadel, Grimvale e as áreas intermediárias de Bigfoot’s Burden e Dangerous Depths.
- Condições temporárias são exibidas junto aos indicadores e têm filtro próprio no planejador: biblioteca submersa, Deeplings, Feroxa, Warzones 4–6 e bosses raros de PoI. Nenhum evento, prazo ou passe é inferido pelo checklist.
- Registros anteriores em andamento preservam os marcos salvos. Quest declarada concluída cobre seus novos marcos; novas quests começam não informadas.
- Referências e requisitos disponíveis em cada card. Total: 44 quests/etapas, 179 marcos, 84 spots e 95 bosses com acesso mapeado.

### Hunts regionais e acesso dos Djinns — 05/12/2026

- Twenty Miles Beneath the Sea incluída com três marcos: portal oeste após devolver o anel, Drowned Altars e Birthing Grounds. A hunt oeste usa somente o primeiro; a composição depende de The Fire-Feathered Serpent.
- Associadas as hunts de Killer Caimans e Stampors à missão 8 de The New Frontier, sem impor a arena posterior.
- Facções dos Djinns passam a aparecer também em Acessos a hunts. Entrada secreta na fortaleza inimiga, porta de Yalahar e comércio têm marcos separados; a escolha exclusiva de facção continua protegida. Corrigidas as notas que exigiam a última missão para entrar na fortaleza.
- Lightbearer em Forbidden Lands e Ramoa exige a rota regional e permanece condicionado ao evento, sem previsão de invasão.
- Fontes: https://tibia.gg/en/wiki/twenty-miles-beneath-the-sea ; https://tibia.gg/en/wiki/the-new-frontier ; https://tibia.gg/en/wiki/the-djinn-war-marid-faction ; https://tibia.gg/en/wiki/the-djinn-war-efreet-faction ; https://tibia.fandom.com/wiki/Magician_Quarter/Marid_Territory ; https://tibia.gg/en/wiki/the-lightbearer .
- Total: 45 quests/etapas, 186 marcos, 93 locais e 95 bosses com acesso mapeado. Registros em andamento mantêm suas marcações; concluir explicitamente a quest cobre todos os seus marcos.

### Portões de Yalahar e quests iniciais — 05/12/2026

- In Service of Yalahar: nove marcos para relatórios dos guardas, seis mecanismos centrais, entrada na batalha e recompensa. O nível 80 é indicado somente na batalha final.
- Sea of Light: planos, Rare Crystal e Mirror Crystal; separadas as Lost Mines de Edron e a sala de The Collector em Vega.
- Ravenous Madness: missão, cogumelo após Trollwut e entrega a Benjamin. Os 20 Rabid Wolves são opcionais; nenhum abate é inferido do analyser.
- Nove hunts adicionais de Yalahar associadas à viagem inicial. Portões centrais opcionais não são impostos como requisitos de caça. Barcos de Karith e permissão dos Djinns permanecem separados.
- Não atribuídos indicadores permanentes de boss a combates que não estão no catálogo de Bosstiary. Cavernas de caça regulares não exigem completar estas quests.
- Fontes por card: https://tibia.gg/en/wiki/in-service-of-yalahar ; https://tibia.gg/en/wiki/sea-of-light ; https://tibia.gg/en/wiki/ravenous-madness-quest .
- Total: 48 quests/etapas, 201 marcos, 102 locais e 95 bosses com acesso mapeado. Novos registros começam não informados; progresso existente preservado.

### Disponibilidade sazonal e Oskayaat — 05/12/2026

- Weretigers iniciais associados à viagem de Oskayaat. Fog Portal de seis mosaicos fica separado e não é imposto à caça inicial.
- Os três acampamentos cadastrados de Nomads e os dez basins do Lightbearer passam a exibir disponibilidade condicionada. Condições sem quest pessoal também entram no filtro do planejador; não criam progresso nem afirmam que o evento está ativo.
- Indicadores sem quest pessoal são informativos e não abrem um checklist sem relação com o local. FAQ explica a diferença entre condição e acesso registrado.
- Hatchery revisado: fontes confirmam localização/fauna, mas não uma etapa obrigatória específica. Mantido sem requisito pessoal inventado.
- Corrigida a rolagem lateral do modal de hunts em telas estreitas: colunas, avatar, metadados e referências respeitam a largura disponível.
- Fontes: https://tibia.gg/en/wiki/grimvale ; https://www.tibiawiki.com.br/wiki/Hatchery ; https://tibia.gg/en/wiki/nomads-mini-world-change ; https://tibia.gg/en/wiki/the-lightbearer .
- Mantidas 48 quests/etapas e 201 marcos; agora 114 locais com requisitos e/ou condições cadastradas, além de 95 bosses.

### Mage’s Tower, cavalos e mudanças de mundo — 05/12/2026

- Novo marco de missão 2 de The New Frontier para Mage’s Tower, distinto de Muggy Plains e da rota geral de Zao. Yielothax permanece condicionado ao portal; os 250 abates são condição separada e consumível de Raging Mage, sem inferência pelo bestiário.
- Horse Station indica o estado de cavalos soltos, sem garantir Wild Horse.
- Lake Equivocolao distingue explicitamente Bog Frogs no lago sujo e Filth Toads no lago limpo. A condição do mundo deve ser conferida com Yawno ou guia.
- Fury Gates indica portal ativo, Premium, promotion e nível 60+; Postman não é imposto à hunt. Furyosa permanece uma aparição rara, sem garantia pelo portal aberto.
- Fontes: https://tibia.gg/en/wiki/the-mages-tower-world-change ; https://tibia.gg/en/wiki/horse-station-world-change ; https://www.tibiawiki.com.br/index.php?title=Lake_Equivocolao ; https://tibia.gg/en/wiki/twisted-waters-world-change ; https://tibia.fandom.com/wiki/Fury_Dungeon ; https://tibia.gg/en/wiki/furyosa .
- Total: 48 quests/etapas, 202 marcos, 119 locais e 97 bosses com requisitos e/ou condições registrados. Progresso anterior em andamento preserva os marcos salvos.

### Cobertura dos locais dependentes de eventos — 05/12/2026

- Todos os spots atualmente marcados como `world change` ou `event` no catálogo passam a ter aviso de disponibilidade revisado. Isso não representa consulta ao estado atual do mundo.
- Hive separa estágio global e feromônio pessoal das salas de recompensa. Poacher Caves distingue animais, caçadores e lobos; corrigido o nome da mudança nas notas da hunt.
- Overhunting limita a presença de White Deer, sem apresentar toda a fauna de Femor Hills como exclusiva. Thornfire, Insectoid Invasion e Demon Wars explicitam as condições de composição.
- Nightmare Isles informa entrada variável; Chyllfroest informa a temporada de 1º de abril a 1º de maio, confirmada na notícia oficial da CipSoft.
- Horestis separa a composição da tumba, os Honour Guards no deserto e as entradas pessoais ganhas ao quebrar jarros. Nenhum saldo consumível é registrado como conclusão permanente.
- Fontes: https://tibia.gg/en/wiki/war-against-the-hive ; https://tibia.gg/en/wiki/poacher-caves-mini-world-change ; https://tibia.gg/en/wiki/overhunting-world-change ; https://tibia.gg/en/wiki/thornfire-world-change ; https://tibia.gg/en/wiki/nightmare-isles-mini-world-change ; https://tibia.gg/en/wiki/insectoid-invasion-world-change ; https://tibia.gg/en/wiki/demon-wars-world-change ; https://www.tibia.com/news/?id=8723&subtopic=newsarchive ; https://tibia.gg/en/wiki/the-mummys-curse-world-change ; https://tibia.fandom.com/wiki/Horestis_Tomb .
- Total: 48 quests/etapas, 202 marcos, 130 locais e 98 bosses com requisitos e/ou condições registrados. Mantida a ordenação crescente por nível recomendado e o progresso dos personagens.

### Threatened Dreams completa: Feyrist e Candia — 05/12/2026

- A antiga entrada única de Feyrist foi expandida para 15 marcos: Troubled Animals, Fairy Treasure, Kroazur, fadas/recipientes, Three Lights, barreira, Swan Feather Cloak, receita, Candia, Candy Lipstick, Stolen Sweets, Sugar Daddy, minas/carnaval, Family Feud e encerramento com taffy bunny.
- Acesso permanente a Candia registrado separadamente da receita e do conteúdo posterior. A Dream Come True precede a chave; os acessos de Katex e The Flaming Orchid são exigências da recuperação dos doces, não da viagem inicial.
- Kroazur exige confirmar o acesso à ilha e a etapa dos 200 abates; Sugar Daddy exige Candia, A Dream Come True e a missão de Candis. Nenhuma kill é inferida e Sweet Dreams não é imposta ao acesso de bosses de outras quests.
- Compatibilidade específica: registros antigos de Threatened Dreams com status completed e somente Feyrist marcado são apresentados como em andamento, conservando exatamente a entrada confirmada. Uma nova conclusão explícita salva os 15 marcos. Outras quests mantêm a política anterior.
- Ordenação por nível mantida. A referência de nível distingue etapas iniciais, história paralela Free Account e combates posteriores.
- Fontes: https://tibia.gg/en/wiki/threatened-dreams ; https://tibia-wiki.com/15.00/en/quests/Threatened_Dreams_Quest ; https://www.tibiawiki.com.br/wiki/Threatened_Dreams_Quest .
- Total: 48 quests/etapas, 216 marcos, 130 locais e 100 bosses com requisitos e/ou condições cadastrados.

### Hunts verificadas de Candia — 05/12/2026

- Chocolate Mines cadastrada com Candy Horror, Nibblemaw e Honey Elemental. Dessert Dungeons cadastrada com Angry Sugar Fairy, Candy Floss Elemental e Goggle Cake.
- As listas usam a fauna regular de combate confirmada pela TibiaWiki BR; bosses, NPCs e criaturas de salas separadas não entram no circuito sugerido.
- As duas hunts usam a entrada de Feyrist e a confirmação de Candia, sem exigir a conclusão das tarefas de Candis, do carnaval ou da quest inteira.
- Nível geral 350+ conforme referência BR. Guias de vocações específicas podem usar níveis menores, mas não são generalizados para todos os personagens. Densidades relativas explicitamente estimadas; nenhuma promessa de XP/h ou profit.
- Fontes: https://www.tibiawiki.com.br/wiki/Chocolate_Mines ; https://www.tibiawiki.com.br/wiki/Dessert_Dungeons ; https://intibia.com/pt/database/locations/chocolate-mines ; https://intibia.com/es/database/locations/dessert-dungeons .
- Total: 259 huntspots, 132 locais com requisitos/condições, 48 quests/etapas, 216 marcos e 100 bosses com requisitos/condições.

## Badges de Animus, quests e acessos — 05/12/2026

- Domínio das almas: 1, 10, 50, 100 e 200 espécies únicas com Animus.
- Chaveiro de Tibia: 1, 10, 25, 75 e 150 marcos únicos liberados no checklist.
- Cronista de aventuras: 1, 5, 10, 25 e 40 quests concluídas no checklist.
- Quatro conquistas secretas adicionais; requisitos ficam no servidor até o desbloqueio.
- Conta deduplica espécies, quests e marcos entre personagens; badges públicos usam somente o personagem escolhido e respeitam a visibilidade existente.
- Normalização compartilhada com o checklist preserva os registros parciais antigos de Feyrist sem concluir Candia automaticamente.
- Salvamentos atualizam as badges e a comemoração existente; correções podem bloquear novamente uma conquista.

### Camadas pessoais e expansão do mapa

- Camadas por personagem: weekly tasks, objetivos salvos e até dez criaturas iniciadas com menos kills restantes.
- Camadas se somam; filtros adicionais de busca e Bestiary continuam valendo. Weekly não depende de Bestiary incompleto.
- Cobertura exibida por alvo único; alvos sem entrada mapeada são listados explicitamente.
- Nove novos pontos verificados no arquivo de marcadores TibiaMaps (commit bceedc3): Edron/Cormaya werecreatures, Dark Cathedral, Mini Otherworld de Kazordoon, Misguided Hideout, Factory Quarter, Meriana, The Spike e atalho de Banuta.
- Cobertura total: 31 pontos, vinculados a 24 hunts. Marcadores de acesso não representam o circuito interno.
- Corrigidos os links de proveniência dos pontos antigos para data/markers.json.

### Expansão de acessos e viagens no mapa

- Dez pontos verificados adicionais, chegando a 41 pontos e 35 hunts vinculadas.
- Lion’s Rock, Lion Sanctum, Forgotten Tomb, Crystal Grounds, Hidden Lizard Temple, passagem ao Alchemist Quarter e entradas oeste/sul de Water Elementals.
- Teleport de Gray Beach para Fiehonja, vinculado a Drowned Library e Deepling Outpost, e embarque com Dalbrect para Isle of the Kings.
- Nomes e notas distinguem embarque, teleport, passagem e entrada. Não há promessa de rota automática nem de chegada direta ao circuito da hunt.
- Fonte de cada coordenada: marcadores do TibiaMaps, commit bceedc3da9c1de0afaed6d356d7a79ef8b876864.

## Próxima revisão obrigatória — UI/UX e experiência do jogador

Solicitado em 24/12/2026. Incluir na próxima revisão geral uma avaliação dedicada da experiência do usuário, além de código, dados e infraestrutura. Executar fluxos de primeiro acesso, importação, troca de personagem, Minha jornada, planejamento, Mercado e comunidade em mobile/desktop e claro/escuro. Avaliar clareza, esforço, recuperação de erros, acessibilidade e consistência. Roteiro e critérios: [Próxima revisão de UI/UX](proxima-revisao-ui-ux.md).

## Rodada de confiabilidade e Minha jornada — 24/12/2026

- CI passa a descobrir todos os testes JavaScript do diretório de scripts.
- Requisições com tempo máximo e recuperação limitada de leituras transitórias; gravações nunca são repetidas automaticamente.
- Barreira de recuperação de erros por área e na raiz da interface.
- Card compartilhável carrega recursos por URL e incorpora apenas as imagens efetivamente usadas ao gerar o PNG.
- Ferramenta de backup privado e teste de restauração isolada; destino e ativação em produção adiados por escolha do usuário.
- Página Minha jornada reúne objetivos existentes, permite fixar um principal por personagem e mantém seus registros de origem; sem inferência de progresso ou exposição comunitária.


## Qualidade comunitária do Mercado

- Cobertura por mundo e grupo dos itens de coleta: recentes (24h), antigos e sem consulta; ausência de oferta separada de preço desconhecido.
- Reportes por conta e versão, sem remoção automática, com revisão administrativa e justificativa.
- Exclusão/restauração da versão pública sem apagar o histórico pessoal; correções posteriores são conferidas como outra versão.
- Painel recolhido, paginação de 25 registros, controles responsivos e testes de interface claro/escuro e mobile.
- Funcionalidades premium continuam reservadas. Backups de produção continuam sem destino/ativação, conforme opção do usuário.


## Revisão geral de UI/UX — 24/12/2026

- Localização e personagem ativo claros; barra única, navegação direta e busca das demais ferramentas.
- Dashboard compacto, sem duplicação da entrada de hunt; criação inicial sem lista intermediária vazia.
- Conferência de hunts por etapas e abas, ações fixas e destino explícito; atalho para o histórico correto.
- Filtros progressivos dos catálogos e comparativos responsivos; um personagem público dispensa a seleção redundante do perfil.
- Modais nativos compartilhados, foco e Esc consistentes; celebrações aguardam o fechamento das janelas.
- Recuperação legível de erros na entrada online; administração preservada e sem controles inacessíveis a membros comuns.
- Avaliação e limites: [Revisão geral de UI/UX](revisao-ui-ux-2026-12-24.md). Teste integrado com API e banco temporário passa a fazer parte do CI.


## Orientação contextual de primeiro uso

- Guia opcional no Dashboard após o primeiro cadastro/importação da conta; usuários anteriores aderem por Configurações.
- Três passos reconhecidos por registros próprios: personagem, progresso e objetivo. Nenhuma etapa é concluída apenas ao clicar.
- Preferência persistida por conta, com revisão para concorrência, ocultação e restauração enquanto houver passos pendentes.
- Conclusão verificada no servidor e persistida para não reaparecer após apagar uma hunt ou um objetivo.
- Primeira criação vai direto ao Dashboard; escolha de objetivo mostra uma orientação junto ao Bestiary. Detalhes em [Primeiros passos](primeiros-passos.md).


### Quests e acessos · revisão de conteúdo e UX (25/12/2026)

- [x] Benefício resumido na lista; mínimo, recomendação e requisitos anteriores separados nos detalhes.
- [x] Seções de etapas, benefícios, encontros e referências; sem duplicação de cosméticos.
- [x] Atalhos para pré-requisito e marco pendente, sem deduzir ou alterar progresso.
- [x] Seis resumos de preparação com fonte e data; referências do Quest Log ampliadas de 16 para 20 quests.
- [x] Cobertura editorial por marco e filtros de lacunas / pré-requisitos.
- [ ] Ampliar gradualmente os resumos e referências nas 54 quests ainda sem entrada específica do Quest Log; conferir por fonte e etapa.
- [ ] Próxima revisão de UX: observar a compreensão de mínimo, recomendação e estado desconhecido com usuários reais em celular.

Ver [guia e limites de cobertura](quest-log-guide.md).


### Quests regionais · 28/12/2026

- [x] 20 Years a Cook, An Uneasy Alliance e Oramond cadastradas com fontes e preparação.
- [x] The Lost Brother enriquecida sem duplicar ou alterar o marco salvo.
- [x] Entradas de Bulltaur Lair / Nimmersatt e The Dragon Hoard separadas de vitórias e recompensas.
- [x] Oramond como checklist de conferência; ranks permanecem em Rathleton.
- [x] Sprite e recompensa Draccoon Herald integrados à galeria; posse permanece manual.
- [x] Missão 6 de New Frontier como pré-requisito explícito de An Uneasy Alliance, sem inferência dos registros antigos.
