"""Curated access checkpoints. No progress is inferred from kills or quest dependencies."""
REVIEWED='2026-12-05'
COMMUNITY_SOURCE='https://www.reddit.com/r/TibiaMMO/comments/1ncwctm/most_important_quests_access_quality_of_life_qol/'


def milestone(slug,title,requirement,spots=(),bosses=()):
    return dict(slug=slug,title=title,requirement=requirement,spots=list(spots),bosses=list(bosses))


def quest(slug,name,categories,minimum,recommended,source,milestones,notes='',dependencies=(),exclusive=None,level_note=''):
    return dict(slug=slug,name=name,categories=categories,required_level=minimum,recommended_level=recommended,
                source_url=source,reviewed_at=REVIEWED,milestones=milestones,notes=notes,
                dependencies=list(dependencies),exclusive_group=exclusive,level_note=level_note)


QUESTS=(
 quest('barbarian-test','Barbarian Test',['hunts','qol'],0,25,'https://tibia.fandom.com/wiki/Barbarian_Test_Quest',[
  milestone('buddel','Viagens com Buddel','Concluir o teste bárbaro e liberar as viagens com Buddel.')]),
 quest('ice-islands','The Ice Islands',['hunts'],0,130,'https://tibia.fandom.com/wiki/The_Ice_Islands_Quest/Spoiler',[
  milestone('tyrsung','Tyrsung','Concluir a primeira missão e iniciar a segunda de The Ice Islands; confirmar a viagem com Buddel.',('tyrsung-jotunar',)),
  milestone('helheim','Helheim','Iniciar The Secret of Helheim.',('helheim-upper-floors','helheim-lower-floors','helheim-isolated-strong-rooms')),
  milestone('inukaya','Inukaya e trenós','Concluir Cure the Dogs e confirmar a viagem de trenó.'),
  milestone('formorgar','Formorgar Mines','Iniciar Formorgar Mines 1: The Mission. Atalhos e portas internas podem ter requisitos adicionais.',tuple(f'formorgar-mines-floor-{n}' for n in (2,3,4,5,7,8)))],
  'O nível sugerido considera os combates finais da quest, não cada ilha. Buddel e as etapas liberadas devem ser conferidos separadamente.',('barbarian-test:buddel',)),
 quest('threatened-dreams','Threatened Dreams · Feyrist e Candia',['hunts','bosses','qol'],None,100,'https://tibia.gg/en/wiki/threatened-dreams',[
  milestone('feyrist','Troubled Animals · Feyrist','Concluir Troubled Animals; usar gema no santuário.',('feyrist-meadows-day','feyrist-meadows-night','feyrist-underground','feyrist-mountains','feyrist-nightmare')),
  milestone('fairy-treasure','The Fairy Treasure','Reunir o mapa e recolher Butterfly Ring.'),
  milestone('kroazur','A Dream Come True · Kroazur','Confirmar os 200 Enfeebled Silencers/Weakened Frazzlemaws da missão com Maelyrra e o portal.',bosses=('Kroazur',)),
  milestone('fairies','Fadas e recipientes','Libertar cinco fadas; ajudar Aurita/Taegen e obter os recipientes.'),
  milestone('three-lights','Three Lights','Carregar sol de dia; lua e estrelas à noite.'),
  milestone('dream-true','A Dream Come True · barreira','Reparar os 15 pontos; reportar com recipientes vazios.'),
  milestone('swan-cloak','Swan Feather Cloak','Entregar 100 penas; aguardar 20 horas.'),
  milestone('key-recipe','Sweet Dreams · receita','Resgatar a Forest Fury invisível e obter a receita.'),
  milestone('candia','Sweet Dreams · Candia','Após A Dream Come True, preparar a Gingerbread Key e atravessar o donut.',('candia-chocolate-mines','candia-dessert-dungeons')),
  milestone('candy-language','Candy Lipstick','Cumprimentar Sugar Plum Fairy e usar Candy Lipstick.'),
  milestone('stolen-sweets','Stolen Sweets','Entregar os doces de Kroazur, Katex, Flaming Orchid e Gorga.'),
  milestone('sugar-daddy','Candis · sala de Sugar Daddy','Aceitar a primeira missão de Candis e confirmar o portal.',bosses=('Sugar Daddy',)),
  milestone('chocolate-mines','Chocolate Mines e carnaval','Vencer Sugar Daddy, reparar três paredes e coletar cinco meles; reportar.'),
  milestone('family-feud','Family Feud · Pegasus Feather','Completar a missão da Tooth Fairy e reportar a Dulcineo.'),
  milestone('cherry','Put the Cherry in the Cage','Encontrar taffy bunny e reportar à Sugar Plum Fairy.')],
  'A chave usa xaropes na ordem Moon Melon, Raspberry e Lemon. Stolen Sweets exige acessos próprios de Grimvale e Asura Palace; não são requisitos adicionais da viagem inicial a Candia. Three Lights respeita o ciclo dia/noite. Registros antigos que só confirmavam Feyrist preservam essa etapa; os novos marcos precisam de confirmação.',
  level_note='30 é o mínimo da linha principal; Fairy Treasure é uma etapa paralela Free Account. 100 é referência das etapas originais, não garantia de segurança para todos os combates de Sweet Dreams.'),
 quest('blood-brothers','Blood Brothers',['hunts','bosses'],40,110,'https://www.tibiawiki.com.br/wiki/Blood_Brothers_Quest',[
  milestone('vengoth','Viagem a Vengoth','Chegar à missão 4 e confirmar a passagem com Harlow.',('vengoth-surface','vengoth-mountains')),
  milestone('castle','Rotas do castelo de Vengoth','Avançar nas missões internas e confirmar acesso à torre e ao andar desejados; a viagem à ilha não libera todas as portas.',('vengoth-southeast-tower','vengoth-southwest-tower','vengoth-northeast-tower','vengoth-northwest-tower','vengoth-north-tower'),('Boreth','Lersatio','Marziel','Arthei'))],
  'O nível recomendado é para os combates com bosses. Portas, invocações e progressão interna ainda precisam ser conferidas na fonte.'),
 quest('ape-city','The Ape City',['hunts'],0,130,'https://tibia.fandom.com/wiki/The_Ape_City_Quest',[
  milestone('forbidden','Forbidden Lands','Avançar até a etapa que autoriza a entrada nas Forbidden Lands.',('forbidden-lands-hydras','forbidden-lands-tiquanda')),
  milestone('banuta','Entrada de Deeper Banuta','Liberar o acesso nas etapas finais de The Ape City. Não confirma os pisos de Wrath of the Emperor.')]),
 quest('new-frontier','The New Frontier',['hunts'],None,110,'https://www.tibiawiki.com.br/wiki/The_New_Frontier_Quest',[
  milestone('muggy-plains','Muggy Plains e Zalamon','Avançar The New Frontier até a missão 8 e confirmar a porta de Zalamon e o teleport para Muggy Plains.'),
  milestone('zao','Rota de Farmine para Zao','Liberar a viagem de Farmine à superfície de Zao; cidades, muralhas e áreas internas têm progressão própria.',('zao-steppe-surface','zao-steppe-killer-caiman-cave','zao-orc-fortress-marauders'))],
  'Este marco não confirma o acesso a Razachai ou a todas as áreas de Zao.',level_note='As últimas missões têm barreiras de nível; confira a etapa específica na fonte.'),
 quest('wrath-emperor','Wrath of the Emperor',['hunts'],80,130,'https://tibia.gg/pt-br/wiki/wrath-of-the-emperor',[
  milestone('zzupplies','Primeira entrega de Zzuppliezz','Concluir a task de suprimentos exigida na progressão inicial de Wrath of the Emperor. A tarefa repetível não é contada automaticamente.'),
  milestone('deep-banuta','Pisos profundos de Banuta','Liberar o percurso da missão Sacrament of the Snake; a entrada inicial de Banuta não confirma estes pisos.',('deeper-banuta','banuta-floor-6-guardians','banuta-floor-8-souleaters')),
  milestone('razachai','Razachai','Liberar as etapas de infiltração e o percurso correspondente em Razachai.',('zao-lizard-city','razachai-inner-sanctum-drakens'))],
  'Exige também Children of the Revolution e sua progressão de tasks. O mínimo 80 se aplica a uma porta de missão, não a todas as etapas iniciais.',('ape-city:banuta','new-frontier:zao','children-revolution:phantom-army')),
 quest('bigfoots-burden',"Bigfoot's Burden",['hunts','bosses'],80,120,'https://www.tibiawiki.com.br/wiki/Bigfoot%27s_Burden_Quest',[
  milestone('warzone-1','Warzone 1','Liberar a entrada da Warzone 1 com a reputação e os itens exigidos.',('warzone-1',),('Deathstrike',)),
  milestone('warzone-2','Warzone 2','Liberar a entrada da Warzone 2 e conferir as condições de entrada e da sequência.',('warzone-2',),('Gnomevil',)),
  milestone('warzone-3','Warzone 3','Liberar a entrada da Warzone 3 e conferir as condições de entrada e da sequência.',('warzone-3',),('Abyssador',))],
  'O nível 120 é uma referência geral da quest. As Warzones e os bosses exigem equipe e preparo maiores. Entradas podem consumir itens; marcar acesso não elimina esses custos.'),
 quest('dangerous-depths','Dangerous Depths',['hunts','bosses'],100,200,'https://tibia.gg/en/wiki/dangerous-depths',[
  milestone('warzone-4','Warzone 4','Obter os pontos da facção correspondente e confirmar a entrada. Pontos e dispositivos podem ser consumidos.',('warzone-4',),('The Baron From Below',)),
  milestone('warzone-5','Warzone 5','Obter os pontos da facção correspondente e confirmar a entrada. Pontos e dispositivos podem ser consumidos.',('warzone-5',),('The Count Of The Core',)),
  milestone('warzone-6','Warzone 6','Obter os pontos da facção correspondente e confirmar a entrada. Pontos e dispositivos podem ser consumidos.',('warzone-6',),('The Duke Of The Depths',))],
  'As três facções têm acessos separados. O checklist não acompanha o saldo de pontos, os dispositivos ou o cooldown.'),
 quest('travelling-trader','The Travelling Trader',['qol'],0,50,'https://tibia.fandom.com/wiki/The_Travelling_Trader_Quest',[
  milestone('rashid','Negociar com Rashid','Concluir as missões do mercador e liberar a negociação.')]),
 quest('djinn-blue','The Djinn War — Marid',['qol'],40,75,'https://www.tibiawiki.com.br/wiki/The_Djinn_War_Quest',[
  milestone('trade','Djinns azuis','Concluir a facção Marid para negociar com Nah’Bob e Haroun.')],
  'A escolha de facção é exclusiva no jogo. O tracker não escolhe uma facção automaticamente.',exclusive='djinn'),
 quest('djinn-green','The Djinn War — Efreet',['qol'],40,75,'https://www.tibiawiki.com.br/wiki/The_Djinn_War_Quest',[
  milestone('trade','Djinns verdes','Concluir a facção Efreet para negociar com Alesar e Yaman.')],
  'A escolha de facção é exclusiva no jogo. Corrija a outra facção no checklist antes de trocar este registro.',exclusive='djinn'),
 quest('postman','The Postman Missions',['qol'],0,25,'https://tibia.fandom.com/wiki/The_Postman_Missions_Quest',[
  milestone('mailboxes','Mailboxes e benefícios de carteiro','Concluir as missões que liberam as mailboxes lacradas e os benefícios da quest.')]),
 quest('dream-courts','The Dream Courts',['hunts','bosses'],250,350,'https://tibia.gg/en/wiki/the-dream-courts',[
  milestone('courts','Portais das Summer e Winter Courts','Pedir a Myzzi a liberação dos portais.',('dream-courts-summer','dream-courts-winter')),
  milestone('carnivors',"Carnivora’s Rocks",'Pedir a Andrew Lyze a abertura da caverna na etapa Unsafe Release.',('tiquanda-carnivoras-rocks',)),
  milestone('cellar','Passagem selada da Haunted Cellar','Iniciar com Stricken Soul e usar o balde de ectoplasma para atravessar a porta.',('poh-haunted-nexus-rippers',)),
  milestone('cathedral','Buried Cathedral','Restaurar os três portais das Haunted Houses e atravessar a passagem da Cellar.',('buried-cathedral-spectres',)),
  milestone('faceless','Sala de Faceless Bane','Obter as quatro palavras e resolver os livros da catedral.',bosses=('Faceless Bane',)),
  milestone('labyrinth','Dream Labyrinth','Carregar as oito ward stones e reportar a Vanys ou Undal.',('dream-courts-summer','dream-courts-winter')),
  milestone('seven-keys','Keeper of the 7 Keys · Dream Scar','Resolver os sete enigmas das portas do labirinto e confirmar a passagem até Dream Scar.'),
  milestone('arena','Arena Dream Scar','Registrar a participação com Shirtalis ou Farhilorn e confirmar o acesso à arena.',bosses=('Plagueroot','Malofur Mangrinder','Maxxenius','Alptramun','Izcandar the Banished')),
  milestone('nightmare','The Nightmare Beast','Acumular cinco vitórias na arena, inclusive repetindo o mesmo boss, e confirmar a abertura do portal final.',bosses=('The Nightmare Beast',))],
  'Portais, labirinto e arena são etapas distintas. Os spots das Courts incluem setores do labirinto. A arena oferece um boss rotativo por server save: confira a placa local. O checklist não consulta essa rotação nem infere vitórias. Cooldowns e condições das lutas continuam valendo.',('threatened-dreams:feyrist','ice-islands:tyrsung'),level_note='350+ é a referência para arena e boss final; não é uma recomendação solo para cada acesso.'),
 quest('order-falcon','The Order of the Falcon',['bosses'],250,350,'https://www.tibiawiki.com.br/wiki/The_Secret_Library_Quest',[
  milestone('oberon','Sala de Grand Master Oberon','Avançar na investigação da Ordem do Falcão com Dedoras e vencer os cinco mini-bosses que liberam as barreiras até a sala de Oberon.',bosses=('Grand Master Oberon',)),
  milestone('investigation','Investigação dos Falcons concluída','Recolher os nove documentos e derrotar Grand Master Oberon; conferir a conclusão desta investigação no Quest Log.')],
  'Este registro acompanha somente a etapa Order of the Falcon de The Secret Library. Concluí-lo não significa concluir a biblioteca inteira. O atalho por Zao tem condições próprias.',level_note='O recomendado vem da quest principal; a segurança de cada combate depende da equipe e do equipamento.'),
 quest('order-cobra','The Order of the Cobra',['bosses'],250,300,'https://www.tibiawiki.com.br/index.php?stableid=289270&title=The_Order_of_the_Cobra_Quest',[
  milestone('scarlett','Sala de Scarlett Etzel','Avançar por Gaffir, Custodian e Guard Captain Quaid, cumprir a etapa da carroça e resolver o xadrez para liberar a sala.',bosses=('Scarlett Etzel',)),
  milestone('investigation','Investigação dos Cobras concluída','Derrotar Scarlett Etzel e conferir a conclusão da etapa Order of the Cobra no Quest Log de Grave Danger.')],
  'Este registro acompanha a etapa dos Cobras, não a conclusão de Grave Danger inteira. A primeira visita à fortaleza não libera automaticamente Scarlett. Portão, chave e salas internas têm condições próprias.'),
 quest('order-lion','The Order of the Lion',['bosses','qol'],250,250,'https://tibia.gg/en/wiki/the-order-of-the-lion',[
  milestone('castle','Castelo de Bounac','Ajudar Evrard e os cinco moradores para obter a passagem com Bounac Guard.'),
  milestone('drume','Batalha de Drume','Avançar com Kesar, enfrentar Fugue e concluir a negociação; confirmar a liberação do campo de batalha.',bosses=('Drume',))],
  'A progressão respeita o dia e a noite de Tibia. Kesar exige as investigações dos Falcons e Cobras concluídas antes de liberar a sequência de Drume. O nível recomendado não garante uma luta solo segura.',('order-falcon:investigation','order-cobra:investigation')),
 quest('shattered-isles','The Shattered Isles',['hunts','qol'],20,65,'https://tibia.gg/en/wiki/the-shattered-isles',[
  milestone('meriana','Meriana','Cumprir os pedidos de Eleonore e confirmar a passagem com Sebastian.',('meriana-gargoyle-sanctuary','meriana-surface-bestiary')),
  milestone('laguna','Laguna Islands','Resolver o encantamento de Marina e liberar as viagens de tartaruga.',('laguna-islands-tortoises',)),
  milestone('nargor','Nargor','Ganhar a confiança dos moradores de Meriana e confirmar a viagem a Nargor.',('nargor-undead-cave-ghosts',)),
  milestone('goroma','Viagem a Goroma','Ajudar Jack Fate com as 30 madeiras e liberar a viagem direta.',('goroma-pirates-sea-captain',)),
  milestone('volcano','Barreira de Goroma','Entregar o livro e cumprir o contrafeitiço de Chondur para atravessar a barreira.',('goroma-cults','goroma-hellgorge-fire-devils'))],
  'Ilha, barreira e viagens são liberações distintas. O acesso a Nargor não confirma a taverna. Forbidden Islands e Ferumbras Citadel têm etapas adicionais não mapeadas neste registro. Custos de viagem continuam valendo.'),
 quest('pirates-tail',"A Pirate’s Tail",['hunts','bosses','qol'],0,250,'https://tibia.gg/en/wiki/a-pirates-tail',[
  milestone('rascacoon','Rascacoon e Exotic Cave','Obter 1.500 pontos nas Pirat Raids e confirmar com Eustacio a passagem para Rascacoon.',('exotic-cave','rascacoon-pirat-mine')),
  milestone('tentugly','Viagem de Tentugly','Reunir 1.200 Trust Points com os Rascoohan e trocar com Tik’hi Tak’he pela liberação permanente do teleporte.',bosses=("Tentugly's Head",)),
  milestone('wreckoning','The Wreckoning','Derrotar Tentugly pela primeira vez e confirmar a rota segura com Captain Jack Rat.',('the-wreckoning-pirats',),('Ratmiral Blackwhiskers',))],
  'Pontos das raids e Trust Points são contagens diferentes. O atalho de Venore requer a primeira visita e conversa na ilha. A liberação de Ratmiral não elimina as etapas da batalha.',level_note='250 é a referência da quest completa; não é o mínimo exigido para acessar Exotic Cave.'),
 quest('way-yalahar','The Way to Yalahar',['hunts','qol'],0,None,'https://tibia.gg/en/wiki/in-service-of-yalahar',[
  milestone('city','Viagem a Yalahar','Liberar a passagem pela Explorer Society no rank Novice ou pela rota alternativa de conta gratuita.',('yalahar-pirates','yalahar-elves','yalahar-bog-raiders'))],
  'Registra somente a viagem inicial, não a conclusão de In Service of Yalahar nem todas as portas dos quarters. Os demais setores continuam sem mapeamento completo.',level_note='O mínimo 80 da quest principal é exigido após a missão 9, não para a viagem inicial. Não há recomendação numérica consolidada para esta etapa.'),
 quest('yalahar-searoutes','Searoutes around Yalahar',['qol'],0,None,'https://tibia.gg/en/wiki/in-service-of-yalahar',[
  milestone('karith','Rotas marítimas de Karith','Entregar a Karith os produtos de cinco cidades para liberar as rotas marítimas regulares.')],
  'Esta missão é opcional. Viajar pela Explorer Society ou concluir In Service of Yalahar não confirma que as rotas de Karith estejam liberadas.',('way-yalahar:city',)),
 quest('cults-tibia','Cults of Tibia',['hunts','bosses'],8,150,'https://tibia.gg/en/wiki/cults-of-tibia',[
  milestone('humans','Carlin Cults','Confirmar a passagem pelo cemitério e pelas portas com a Key 3520.',('carlin-cults-of-tibia',)),
  milestone('barkless','Barkless Trial Zone','Pedir a missão a Tigo e liberar a entrada.',('ab-barkless-trial-zone',)),
  milestone('misguided','Misguided Hideout','Atravessar o Water Vortex e pedir passagem a Noozer.',('outlaw-camp-misguided-hideout',)),
  milestone('minotaurs','Minotaur Cults','Pedir a missão a Jamesfrancis para entrar na área de caça.',('mintwallin-minotaur-cults',)),
  milestone('life','Caverna Exanima','Aceitar com Angelo a investigação dos trabalhadores desaparecidos.',('darashia-caverna-exanima',)),
  milestone('false-god','The False God','Abater os 50 Minotaur Cults pedidos e reportar a Jamesfrancis para liberar o boss.',bosses=('The False God',)),
  milestone('hunger','Ravenous Hunger','Concluir as provas, purificação, dez símbolos e o Cult Object dos Barkless.',bosses=('Ravenous Hunger',)),
  milestone('souldespoiler','The Souldespoiler','Completar os cinco exorcismos com o Rubbish Amulet para atravessar a barreira.',bosses=('The Souldespoiler',)),
  milestone('arts','Patron of the Arts · Denominator','Concluir a investigação do museu, resolver as cinco perguntas e reportar a Gerimor. Não há boss nesta etapa.'),
  milestone('voidborn','The Unarmored Voidborn','Atravessar as três barreiras dos orcs com as transformações correspondentes para liberar o caminho da alavanca.',bosses=('The Unarmored Voidborn',)),
  milestone('sandking','The Sandking','Investigar o oásis com Angelo, analisar a água e aplicar o contragente.',bosses=('The Sandking',)),
  milestone('malice','Essence of Malice','Coletar dez almas verdes e dez azuis no Forbidden Temple para liberar os pisos até a alavanca.',bosses=('Essence Of Malice',)),
  milestone('source','The Source of Corruption','Derrotar os seis bosses dos cultos, reportar os resultados a Gerimor e confirmar a liberação do portal final.',bosses=('The Source Of Corruption',))],
  'A hunt não confirma provas ou vitórias. Os cultos são independentes; a maioria pode começar no esconderijo. Gerimor fica em Feyrist. Patron of the Arts termina sem boss. O final depende dos cultos concluídos e reportados. Cooldowns e condições das salas continuam valendo.',level_note='150 é a referência geral da quest; confira o nível específico de cada spot.'),
 quest('forgotten-knowledge','Forgotten Knowledge',['hunts','bosses','qol'],0,200,'https://tibia.gg/en/wiki/forgotten-knowledge',[
  milestone('energy','Energy Portal','Entregar 50 Marsh Stalker Feathers a Albinius.',('cosmic-chamber-servant-replicas',)),
  milestone('death','Death Portal','Entregar 50 Pelvis Bones a Albinius.',('old-masonry-shapers',)),
  milestone('holy','Holy Portal','Entregar 50 Incantation Notes a Albinius.',('astral-shaper-dungeon',)),
  milestone('earth','Earth Portal · atalho','Entregar 50 Acorns a Albinius. Desecrated Glade também tem entrada por Outlaw Camp.'),
  milestone('tenebris','Caminho de Lady Tenebris','Resolver a investigação do retrato e da chave; levar a Ghostsilver Lantern acesa para atravessar a passagem.',bosses=('Lady Tenebris',)),
  milestone('lloyd','Caminho de Lloyd','Conhecer e concluir o mecanismo das alavancas e dos cinco Golden e cinco Diamond Servant Replicas.',bosses=('Lloyd',)),
  milestone('ice','Ice Portal','Entregar 50 Fish a Albinius.'),
  milestone('fire','Fire Portal','Concluir The New Frontier e aceitar a investigação de Ivalisse.'),
  milestone('frozen','Melting Frozen Horror','Aceitar a missão do ovo com A Dragon Mother.',bosses=('Melting Frozen Horror',)),
  milestone('thorn','The Enraged Thorn Knight','Libertar três papagaios, cultivar cinco árvores e curar a árvore gigante.',bosses=('The Enraged Thorn Knight',)),
  milestone('zyrtarch','Soul of Dragonking Zyrtarch','Encontrar Silus como Strange Chalice e aprender a senha do teleporte.',bosses=('Soul Of Dragonking Zyrtarch',)),
  milestone('time','The Time Guardian','Usar a Time Machine e confirmar a rota pela Old Machine até a alavanca.',bosses=('The Time Guardian',)),
  milestone('lore-keeper','The Last Lore Keeper','Derrotar os seis bosses dos portais elementais e confirmar a passagem pelo Energy Gate dos Halls of Hope.',bosses=('The Last Lore Keeper',))],
  'Abrir os portais não confirma vitórias. Lloyd exige repetir o mecanismo em cada visita. Thorn Knight também pode ser alcançado por Outlaw Camp; Earth Portal é opcional. O portal final exige seis vitórias, não apenas seis caminhos liberados. Cooldowns e condições das salas continuam valendo.'),
 quest('heart-destruction','Heart of Destruction',['bosses'],150,250,'https://tibia.gg/en/wiki/heart-of-destruction',[
  milestone('ankrahmun','Vortex de Ankrahmun · Anomaly','Iniciar com Messenger of Heaven e cumprir os dez abates para liberar o vortex de Ankrahmun.',bosses=('Anomaly',)),
  milestone('zao','Vortex de Zao · Rupture','Cumprir os dez abates para liberar o vortex de Zao.',bosses=('Rupture',)),
  milestone('svargrond','Vortex de Svargrond · Realityquake','Cumprir os dez abates para liberar o vortex de Svargrond.',bosses=('Realityquake',)),
  milestone('hub','Progressão de Eradicator e Outburst','Derrotar Anomaly, Rupture e Realityquake para liberar a sequência no Vortex Hub.',bosses=('Eradicator','Outburst'))],
  'Só um vortex de entrada fica ativo por vez. O checklist registra a progressão de acesso, não a abertura atual nem os puzzles de cada luta. World Devourer exige cinco cargas: esse requisito temporário não é tratado como acesso permanente. A fauna regular de Otherworld não exige concluir a quest.'),
 quest('explorer-society','The Explorer Society',['qol','hunts'],0,110,'https://tibia.gg/en/wiki/the-explorer-society',[
  milestone('novice','Rank Novice','Entregar uma Dwarven Pickaxe a Angus ou Mortimer para entrar na sociedade.'),
  milestone('calassa','Expedição a Calassa','Alcançar Relic Hunter e aceitar The Undersea Kingdom com Berenice; confirmar a viagem com Captain Max.'),
  milestone('bridge-northport','Ponte astral Port Hope–Northport','Concluir The Astral Portals e confirmar a ativação da ponte.'),
  milestone('bridge-svargrond','Ponte astral Liberty Bay–Svargrond','Cumprir as missões de Lurik até The Ice Music para ativar a ponte.')],
  'Cada ponte consome uma Orichalcum Pearl por viagem. Calassa exige equipamento de mergulho; concluir a expedição confirma o acesso permanente. As missões extras de Lurik também dependem da progressão nas Ice Islands. Não estão mapeadas todas as missões da sociedade.',level_note='110 é referência para as missões mais perigosas, não para entrar como Novice.'),
 quest('grimvale','Grimvale',['hunts','bosses','qol'],0,100,'https://tibia.gg/en/wiki/grimvale',[
  milestone('sanctum','Last Sanctum','Avançar The Curse Spreads com Yoem e realizar o ritual de Grimvale.'),
  milestone('leaders','Líderes de Edron e Cormaya','Remover a maldição dos três totens e receber de Daniel Steelsoul a missão dos líderes.',bosses=('Bloodback','Darkfang','Sharpclaw','Black Vixen','Shadowpelt')),
  milestone('shortcut','Atalho Edron–Cormaya','Derrotar os cinco líderes e reportar a Daniel para liberar os Death Portals.'),
  milestone('lion-ring','Lion Sanctum · segundo nível','Avançar An Ancient Feud com Domizian e obter o Lion Ring; equipá-lo na Lion Column.',('darashia-lion-sanctum',)),
  milestone('oskayaat','Viagem a Oskayaat','Avançar Paradise Lost com Domizian e devolver a Ocarina a Tonar.',('oskayaat-murky-caverns',)),
  milestone('mosaics','Fog Portal de Oskayaat','Ativar os seis mosaicos nas cavernas para liberar o portal.')],
  'Atalho não é a entrada convencional das cavernas de caça. A viagem à ilha não libera portas internas. A caça inicial de Weretigers exige a viagem à ilha; os mosaicos liberam o Fog Portal posterior. Feroxa depende da lua cheia; o checklist não consulta o evento.',level_note='100 é a referência geral; Lion Sanctum e Oskayaat exigem preparo maior.'),
 quest('rathleton','Rathleton',['hunts','qol'],0,150,'https://tibia.gg/en/wiki/rathleton-quest',[
  milestone('commoner','Rank Commoner','Gastar 50 pontos em votos válidos com Marvin e pedir a promoção.',('rathleton-catacombs-wrath','rathleton-catacombs-golems','rathleton-catacombs-minotaurs')),
  milestone('citizen','Rank Citizen','Gastar 300 pontos em votos válidos no total e confirmar a promoção com Marvin.',('oramond-glooth-bandits','lower-glooth-factory-south-war-golems'))],
  'Pontos acumulados não equivalem a votos gastos nem a uma promoção recebida. Confirme o rank no jogo. Nas Catacombs, o rank não confirma a composição atual: Wrath, Golem e Minotaur são rotações do mesmo local, determinadas pela votação. Outros ranks e missões não estão mapeados.',level_note='150 é uma referência geral; confira o nível de cada hunt. Oramond West não recebe uma exigência de rank por este checklist.'),
 quest('children-revolution','Children of the Revolution',['hunts','qol'],0,70,'https://tibia.gg/en/wiki/children-of-the-revolution',[
  milestone('phantom-army','Phantom Army e tasks posteriores','Completar as cinco missões com Zalamon, incluindo Phantom Army, para liberar as tasks posteriores e a continuação da linha de Zao.')],
  'A missão final usa equipe de quatro jogadores. A conclusão não marca as tasks repetíveis como cumpridas. Após Wrath of the Emperor, Chartan passa a oferecer essas tasks. Este registro não confirma toda a cidade de Razachai.',('new-frontier:muggy-plains',),level_note='70 é a referência geral; a fonte indica 100+ para maior segurança na missão final.'),
 quest('krailos-hungry','Hungry New World · Krailos',['qol'],0,100,'https://tibia.gg/en/wiki/krailos-quest',[
  milestone('depot','Depot, banco e treinadores de Krailos','Entregar a Larek a Skull Orchid, o Ancient Map e o Ancient Amulet para liberar a grade da tenda.')],
  'Este registro cobre somente Hungry New World, não todas as missões de Krailos. A etapa do mapa usa equipamento de mergulho. O depot não é requisito de entrada das hunts de superfície, ruínas ou Spider Lair.',level_note='100 é a referência da coleção de quests de Krailos, não um mínimo obrigatório para o depot.'),
 quest('kilmaresh','Kilmaresh',['bosses','qol'],0,250,'https://www.tibiawiki.com.br/wiki/Kilmaresh_Quest',[
  milestone('masks','Máscaras de Fafnar’s Wrath','Avançar a investigação de Eshaya e obter as quatro máscaras que permitem atravessar as portas seladas correspondentes das catacumbas.'),
  milestone('wanted','Bosses de Wanted','Aceitar Wanted com Eshaya, consultar Kallimae, cumprir o ritual do espelho com a Ivory Mask e reportar a identificação de Petaris.',bosses=('Neferi The Spy','Sister Hetai','Amenef The Burning')),
  milestone('boats','Atalhos fluviais de Kilmaresh','Concluir as seis missões principais e confirmar os barcos entre Nykri Delta e Ruins of Nuur e entre sul de Issavi e Salt Caves.')],
  'Máscaras, Wanted e barcos são liberações distintas. Sister Hetai exige também o caminho pelas portas das catacumbas. As hunts de superfície não exigem concluir a quest. Outros bosses e setores ainda não estão mapeados. Confira cooldowns e condições de cada entrada.'),
 quest('galthen-city-gold','Galthen and the City of Gold',['hunts','bosses'],0,250,'https://tibia.gg/en/wiki/adventures-of-galthen',[
  milestone('iksupan','Iksupan e caminho de Ahau','Investigar a inscrição, falar com Sandomo e reunir as três partes da Key Intihuatac para entrar na cidade.',('iksupan',),('Ahau',)),
  milestone('sacred-waters','Ritual de Sacred Waters','Na parte II, usar o Ancient Iks Ritual Chalice e conduzir o Ritualwater até uma das bacias no prazo do ritual.'),
  milestone('mitmah','Monumental Gate e Mitmah Vanguard','Concluir as etapas das quatro Mitmah Keys, incluindo tubulações, ritual e portas consagradas, para atravessar o Monumental Gate.',bosses=('Mitmah Vanguard',))],
  'Registra as partes I e II de City of Gold, não Lost Queen nem Adventures of Galthen inteira. Ahau não exige concluir a parte II. Cursed Apes aparecem no ritual; não são tratados como fauna regular da hunt. Custos, itens e condições das etapas continuam valendo.',level_note='250 é a referência geral de Adventures of Galthen; não é uma barreira de nível para Iksupan nem garantia de segurança para Mitmah Vanguard.'),
 quest('within-tides','Within the Tides',['hunts','bosses','qol'],0,150,'https://tibia.gg/en/wiki/within-the-tides',[
  milestone('marapur','Viagem a Marapur','Concluir Of Feathers and Flowers com Tarun, reunir as três mãos e formar o Asuri Talisman para atravessar o portal.'),
  milestone('timira','Caminho de Timira','Avançar Coastal Concerns: preparar a cura dos castores e cumprir os 300 abates de Foam Stalkers e Two-headed Turtles, reportando a Nilavarna.',bosses=('Timira The Many-Headed',))],
  'Chegar à ilha não libera Timira. A missão inicial exige The Lost Brother; confira a referência. Equipamento de mergulho é necessário na etapa submersa. O checklist não conta os 300 abates automaticamente nem registra cooldown. Mountainous Matters e Star-Crossed Lovers não estão mapeadas aqui.',level_note='150 é a referência geral da quest, não uma indicação de segurança para enfrentar Timira solo.'),
 quest('inquisition','The Inquisition',['bosses','qol'],None,150,'https://tibia.gg/en/wiki/the-inquisition',[
  milestone('forge','Demon Forge · Ushuriel','Liberar a missão 7, atingir nível 100 e tocar ao menos um trono de Pits of Inferno.',bosses=('Ushuriel',)),
  milestone('crystal','Crystal Caves · Zugurosh','Derrotar Ushuriel e usar a saída no prazo para liberar a próxima ala.',bosses=('Zugurosh',)),
  milestone('blood','Blood Halls · Madareth','Derrotar Zugurosh e confirmar o desbloqueio pelo teleporte de saída.',bosses=('Madareth',)),
  milestone('vats','The Vats · Latrivan e Golgordan','Derrotar Madareth e confirmar o desbloqueio pela saída.',bosses=('Latrivan','Golgordan')),
  milestone('arcanum','The Arcanum · Annihilon','Derrotar Latrivan e Golgordan e confirmar a próxima ala pela saída.',bosses=('Annihilon',)),
  milestone('hive','The Hive · Hellgorak','Derrotar Annihilon e confirmar o desbloqueio pela saída.',bosses=('Hellgorak',)),
  milestone('blessings','Bênçãos com Henricus','Completar o Shadow Nexus e reportar a Henricus para liberar a compra conjunta das cinco bênçãos regulares.')],
  'Use as saídas no prazo de dois minutos. Kills do analyser não confirmam os teleportes. Ungreez não recebe indicador permanente: reportar a missão fecha sua sala. Roshamuul não exige concluir Inquisition.',level_note='Não há mínimo nas missões 1–6; 100 é obrigatório na última. A etapa final exige equipe preparada.'),
 quest('ferumbras-ascension',"Ferumbras’ Ascension",['bosses'],150,250,'https://tibia.gg/en/wiki/ferumbras-ascension-quest',[
  milestone('entry','Entrada e Hell Hub','Entregar 30 Demonic Essences a Mazarius e obter a Teleportation Rod.'),
  milestone('plagirath','Verminor · Plagirath','Confirmar a rota e os mecanismos do selo de Verminor.',bosses=('Plagirath',)),
  milestone('zamulosh','Bazir · Zamulosh','Confirmar a rota e os mecanismos do selo de Bazir.',bosses=('Zamulosh',)),
  milestone('mazoran','Infernatil · Mazoran','Confirmar a rota e os mecanismos do selo de Infernatil.',bosses=('Mazoran',)),
  milestone('razzagorn','Apocalypse · Razzagorn','Confirmar a rota e os mecanismos do selo de Apocalypse.',bosses=('Razzagorn',)),
  milestone('ragiaz','Ashfalor · Ragiaz','Confirmar a rota e os mecanismos do selo de Ashfalor.',bosses=('Ragiaz',)),
  milestone('tarbaz','Pumin · Tarbaz','Confirmar a rota e os mecanismos do selo de Pumin.',bosses=('Tarbaz',)),
  milestone('shulgrax','Tafariel · Shulgrax','Confirmar a rota e os mecanismos do selo de Tafariel.',bosses=('Shulgrax',)),
  milestone('godbreaker','Sete peças enviadas','Usar a Teleportation Rod nas sete peças da Godbreaker; matar os bosses não basta.'),
  milestone('ascension','Halls of Ascension · batalha final','Após enviar as peças, confirmar o novo portal e a progressão com o Demonic Messenger.',bosses=('Ferumbras Mortal Shell',))],
  'Registra a progressão de acesso. Puzzles, condições de cada visita e cooldowns continuam valendo. O final usa equipe de até 15. Ferumbras Mortal Shell pertence a esta batalha; Ferumbras da invasão não recebe este requisito.',level_note='250 é referência geral, não garantia de segurança para os selos ou o boss final.'),
 quest('sea-serpent','The Hunt for the Sea Serpent',['hunts'],61,61,'https://tibia.gg/en/wiki/the-hunt-for-the-sea-serpent-quest',[
  milestone('hunting-ground','Sea Serpent Area','Preparar a isca para Captain Haba e completar a busca pelo ponto de mergulho. Confirmar a viagem à área de caça.',('sea-serpent-area',))],
  'Exige equipamento de mergulho. A liberação da viagem não elimina o custo nem torna os poços inferiores seguros.'),
 quest('beregar','The Hidden City of Beregar',['hunts','qol'],None,None,'https://tibia.gg/en/wiki/the-hidden-city-of-beregar',[
  milestone('city','Entrada de Beregar','Percorrer as minas de Fenrock e confirmar a entrada na cidade subterrânea.'),
  milestone('wagon','Atalho dos vagões','Ativar o vagão próximo de Nokmir para o retorno às minas.'),
  milestone('going-down','Going Down · elevador','Entregar três Gear Wheels a Xorlosh e liberar o elevador da mina leste.'),
  milestone('royal-route','Royal Rescue · esconderijo dos trolls','Iniciar Royal Rescue com Emperor Rehal, reparar os trilhos e confirmar o percurso até os trolls.',('beregar-furious-trolls',)),
  milestone('rescue','Royal Rescue concluída','Resgatar o prisioneiro e conferir o encerramento da missão no Quest Log.')],
  'Fenrock Dragon Lair e Bonelord Cave não são tratados como recompensa de Royal Rescue. O percurso dos trolls exige Going Down; marcar a rota não confirma o resgate.'),
 quest('liquid-black','Liquid Black',['hunts','bosses','qol'],0,130,'https://tibia.gg/en/wiki/liquid-black',[
  milestone('visitor','First Visitor · Fiehonja','Completar a primeira missão e confirmar a rota entre Gray Beach e Fiehonja.',('deepling-temple-complex','drowned-library')),
  milestone('shortcut','Atalho do templo','Liberar e conferir o atalho entre o templo central e Gray Beach.'),
  milestone('heart','Heart of the Sea','Concluir a tarefa Heart of the Sea e conferir o registro da missão.'),
  milestone('coral','Coral Mine · tarefa realizada','Realizar pessoalmente a coleta de dez caixas de coral no estágio 2. O registro é histórico: não representa um passe ativo.',bosses=('Tanjis','Obujos','Jaul'))],
  'Dark Disintegration controla as áreas. Drowned Library abre no estágio 2. Os bosses exigem estágio 3 e qualificação pessoal do ciclo; a entrada é consumível e a disponibilidade muda no server save. O checklist não consulta o estágio nem o saldo de entradas.'),
 quest('white-raven','The White Raven Monastery',['hunts','qol'],0,45,'https://tibia.gg/pt-br/wiki/the-white-raven-monastery',[
  milestone('passage','Passagem para Isle of the Kings','Devolver a Family Brooch a Dalbrect e confirmar a viagem à ilha.'),
  milestone('catacombs','Catacumbas do monastério','Conversar com Costello sobre Fugio e liberar as portas das catacumbas.',('isle-of-the-kings-catacombs',)),
  milestone('diary','Diário de Fugio','Recuperar o diário em Ghostlands e entregá-lo a Costello.')],
  'A passagem e as catacumbas são etapas distintas. Entrar nos andares proibidos pode gerar multa e impedir o diálogo normal até o pagamento.'),
 quest('lions-rock',"Lion’s Rock",['hunts','qol'],0,70,'https://tibia.gg/en/wiki/lions-rock-quest',[
  milestone('temple','Templo interno · três provas','Completar as três provas e confirmar a entrada pela chama mística.',('lions-rock',)),
  milestone('gems','Ritual das gemas','Resolver o ritual da fonte com as quatro gemas; conferir a conclusão no Quest Log.')],
  'O ritual das gemas é separado do acesso de caça e tem intervalo de 24 horas. A tentativa pode consumir gemas. A montaria não é inferida pelo acesso ao templo.'),
 quest('lost-brother','The Lost Brother',['qol'],0,200,'https://tibia.gg/en/wiki/the-lost-brother-quest',[
  milestone('report','Investigar e reportar a Tarun','Aceitar a busca, examinar os restos em Asura Palace e reportar a descoberta a Tarun.')],
  'Pré-requisito de Within the Tides e da investigação The Lament. Não é requisito para a caça regular em Asura Palace.'),
 quest('pits-inferno','The Pits of Inferno',['hunts','bosses','qol'],None,None,'https://tibia.gg/en/wiki/the-pits-of-inferno',[
  milestone('shortcut','Atalho das salas dos tronos','Entrar em pelo menos uma sala de trono e confirmar a porta de atalho na Necromant House.'),
  milestone('first-spirit','Primeiro espírito de trono','Absorver ao menos um espírito e conferir o registro; é o requisito usado na última missão de The Inquisition.'),
  *[milestone(slug,title,'Absorver o espírito deste trono e conferir a confirmação no Quest Log.') for slug,title in (
   ('verminor','Verminor · Plague'),('infernatil','Infernatil · Inferno'),('tafariel','Tafariel · Damnation'),('pumin','Pumin · Despair'),('apocalypse','Apocalypse · Apocalypse'),('bazir','Bazir · Deceit'),('ashfalor','Ashfalor · Decay'))],
  milestone('rewards','Sala de recompensas','Confirmar os sete espíritos e atravessar as barreiras até a sala de recompensas.')],
  'Entrar em uma sala libera o atalho; absorver um espírito é outra condição. Os sete selos podem ser feitos em qualquer ordem. Os bosses raros não são garantidos. Confira nível, barreiras e preparação de equipe na referência.'),
 quest('secret-library','The Secret Library',['hunts','bosses'],250,500,'https://tibia.gg/en/wiki/the-secret-library',[
  milestone('liquid-death','Liquid Death','Concluir a investigação dos fishmen e reportar o livro de Brokul a Dedoras.'),
  milestone('museum','Bursting at the Seams','Concluir a investigação do museu e reportar a Dedoras.'),
  milestone('lament','The Lament','Completar a investigação dos asuri e reportar a Dedoras; exige Asura Palace Quest e The Lost Brother.'),
  milestone('defiances','The Path of Defiances','Completar os desafios e reportar a investigação a Dedoras.'),
  milestone('isle','High and Dry','Completar a investigação da ilha e reportar a Dedoras.'),
  milestone('library','Entrada da Secret Library','Reportar as seis investigações, incluindo Order of the Falcon, e confirmar a passagem no monastério.',bosses=('Lokathmor','Mazzinor','Ghulosh','Gorzindel')),
  milestone('final','The Scourge of Oblivion','Confirmar as vitórias nos quatro bosses da biblioteca e a passagem para a batalha final.',bosses=('The Scourge of Oblivion',))],
  'Order of the Falcon permanece no próprio registro. As investigações não são inferidas pelo acesso às salas. Brokul e os quatro bosses usam equipe de até cinco; final até dez.',('order-falcon:investigation','liquid-black:visitor','lost-brother:report','white-raven:passage')),
 quest('grave-danger','Grave Danger',['bosses'],250,300,'https://tibia.gg/en/wiki/grave-danger',[
  milestone('start','Missão de Jack Springer','Aceitar a investigação e obter a Vial of Potent Holy Water.'),
  *[milestone(slug,title,'Confirmar a rota e a porta da tumba correspondente.',bosses=bosses) for slug,title,bosses in (
   ('edron','Tumba de Edron',('Count Vlarkorth',)),('ghostlands','Tumba de Ghostlands',('Lord Azaram',)),
   ('cormaya','Tumba de Cormaya',('Earl Osam',)),('thais','Tumba de Ancient Temple',('Duke Krule',)),
   ('darashia','Tumba de Darashia',('Sir Baeloc','Sir Nictros')))],
  milestone('cobra-grave','Tumba de Cobra Bastion','Vencer Gaffir e Custodian e santificar a tumba no subsolo; não exige derrotar Scarlett.'),
  milestone('graves','Doze tumbas santificadas','Concluir as visitas, santificações e combates das doze tumbas e reportar a Jack Springer.'),
  milestone('zelos','Caminho de King Zelos','Após o relato das tumbas, confirmar a passagem da batalha final em Isle of the Kings.',bosses=('King Zelos',))],
  'As seis tumbas sem boss também contam. Salas não confirmam vitórias nem santificação. Bosses regulares: até cinco jogadores; Zelos: até dez. A etapa dos Cobras continua em registro separado.',('blood-brothers:vengoth','white-raven:passage')),
 quest('galthen-lost-queen','Galthen and the Lost Queen',['hunts','bosses','qol'],250,250,'https://tibia.gg/en/wiki/adventures-of-galthen',[
  milestone('crypt','Cripta de Bounac','Após concluir Order of the Lion, investigar Yselda com Kesar e obter o ritual com Lesh, Spectulus e Innkeeper Alphonse.'),
  milestone('forest','Forest of Life','Avançar pela cripta e confirmar a passagem para Forest of Life.',('forest-of-life-carnisylvans',)),
  milestone('yselda','Megasylvan Yselda','Preparar a sopa com 20 Carnisylvan Fingers, dez Carnisylvan Barks e dois Human Teeth e confirmar a entrada.',bosses=('Megasylvan Yselda',)),
  milestone('shortcut','Atalho de retorno','Após a batalha, confirmar o retorno à superfície e o relato a Kesar.')],
  'City of Gold continua independente. Manter os quatro saplings vivos é condição da recompensa de addon, não da entrada na batalha. Itens, intervalo da recompensa e mecânicas continuam valendo.',('order-lion:drume',)),

 quest('twenty-miles','Twenty Miles Beneath the Sea',['hunts'],0,100,'https://tibia.gg/en/wiki/twenty-miles-beneath-the-sea',[
  milestone('west','Lost Mountains · portal oeste','Devolver Brandon’s Wedding Ring a Mr Brandon ao terminar Souls Lost at Sea e confirmar o portal oeste.',('seacrest-grounds-west-serpents',)),
  milestone('altars','Drowned Altars','Recuperar as três placas dos altares e confirmar o relato da segunda missão.'),
  milestone('birthing','The Sunken City · Birthing Grounds','Concluir a busca da Time Compass e entregá-la ao Guardian of the Deep Seas para liberar o último setor.')],
  'A entrada inicial pelo Maelstrom não exige completar a quest. O circuito oeste exige a primeira missão, não as três. Leve equipamento de mergulho contra afogamento. The Fire-Feathered Serpent pode substituir as serpentes por Renegade Quaras; a missão extra do evento não faz parte da conclusão das três missões.'),

 quest('service-yalahar','In Service of Yalahar',['hunts','qol'],None,120,'https://tibia.gg/en/wiki/in-service-of-yalahar',[
  milestone('watchmen','Watching the Watchmen','Visitar os sete guardas e reportar a Palimuth.'),
  *[milestone(slug,title,f'Missão {mission}: pedir a Palimuth a liberação e conferir o mecanismo.') for slug,title,mission in (
   ('alchemist-gate','Atalho · Alchemist Quarter',3),('trade-gate','Atalho · Trade Quarter',4),
   ('arena-gate','Atalho · Arena Quarter',5),('cemetery-gate','Atalho · Cemetery Quarter',6),
   ('sunken-gate','Atalho · Sunken Quarter',7),('factory-gate','Atalho · Factory Quarter',8))],
  milestone('battle','The Final Battle · entrada','Concluir a escolha da missão 9, aceitar a batalha e confirmar a porta de nível 80.'),
  milestone('reward','Recompensa e outfit','Após Azerus, usar o portal e chegar ao fim da sala; reportar a Palimuth para liberar a recompensa.')],
  'Portões centrais são atalhos; também há rotas pelos quarters. Viagem e barcos de Karith ficam separados. A batalha exige equipe e ativação por alguém que ainda não concluiu. Escolhas afetam conquistas e addon.',
  ('way-yalahar:city',),level_note='Missões 1–9 não exigem nível 80; essa barreira é da batalha final. 120 é a referência da quest completa.'),
 quest('sea-light','Sea of Light',['hunts','qol'],0,25,'https://tibia.gg/en/wiki/sea-of-light',[
  milestone('plans','The Plans','Entregar os planos de Shoddy Beggar a Spectulus e aguardar 30 minutos pela análise.'),
  milestone('rare-crystal','The Collector · Rare Crystal','Aceitar a segunda missão, coletar o Rare Crystal nas Lost Mines com Pick e reportar a Spectulus.'),
  milestone('mirror-crystal','The Mirror Crystal','Receber o dispositivo, usar o cristal no Ice Cube em Vega, vencer The Collector e entregar o dispositivo preenchido.')],
  'A caverna de caça das Lost Mines em Edron é distinta da sala de The Collector em Vega. A missão de coleta não é tratada como requisito da fauna regular. Este registro não confirma disponibilidade permanente do boss.'),
 quest('ravenous-madness','Ravenous Madness',['hunts','qol'],8,10,'https://tibia.gg/en/wiki/ravenous-madness-quest',[
  milestone('mission','Missão de Hector','Aceitar a investigação com Hector the Mentor; a etapa de 20 Rabid Wolves é opcional.'),
  milestone('mushroom','Trollwut e Maddening Mushroom','Cruzar a porta da missão, vencer Trollwut fora da porta e recolher o cogumelo após a luta.'),
  milestone('delivery','Entrega a Benjamin','Reportar a Hector e entregar o Maddening Mushroom a Benjamin no depot de Thais.')],
  'A caça regular de Rabid Wolves não depende de concluir a quest. Ragged Rabid Wolves dependem dos portões internos; a missão não garante que estejam abertos. Não há contagem automática dos abates nem confirmação permanente do boss.'),

)


# Cosmetic rewards classify the existing quest without changing its access checkpoints.
# An unlocked route never grants/records the outfit automatically.
for slug,rewards,source in (
 ('service-yalahar',['Yalaharian Outfit e addons'],'https://www.tibiawiki.com.br/wiki/In_Service_of_Yalahar_Quest'),
 ('new-frontier',['Warmaster Outfit'],'https://www.tibiawiki.com.br/index.php?stable=1&title=The_New_Frontier_Quest'),
 ('inquisition',['Demon Hunter Outfit e addons'],'https://www.tibiawiki.com.br/index.php?stable=1&title=The_Inquisition_Quest'),
):
    entry=next(q for q in QUESTS if q['slug']==slug)
    entry['categories'].append('cosmetics')
    entry['cosmetic_rewards']=rewards
    entry['cosmetic_source_url']=source

QUESTS+= (
 quest('citizen-outfits','Citizen Outfits',['cosmetics'],0,None,'https://www.tibiawiki.com.br/index.php?stableid=199972&title=Citizen_Outfits_Quest',[
  milestone('backpack','Addon da mochila','Conferir e concluir a entrega para o addon da mochila com o NPC correspondente à sua região.'),
  milestone('hat','Addon do chapéu','Conferir e concluir a entrega para o addon do chapéu com o NPC correspondente à sua região.')],
  'O outfit básico já está disponível aos personagens; este checklist acompanha apenas os dois addons. Confira itens, Premium Account, NPC e tempo de espera na fonte. Não libera uma hunt ou boss.'),
)
BY_COSMETIC=next(q for q in QUESTS if q['slug']=='citizen-outfits')
BY_COSMETIC['cosmetic_rewards']=['Citizen · mochila','Citizen · chapéu']
BY_COSMETIC['cosmetic_source_url']=BY_COSMETIC['source_url']

def extend(slug, stages, notes=''):
    entry=next(q for q in QUESTS if q['slug']==slug)
    entry['milestones'].extend(stages)
    if notes:entry['notes']=notes

extend('shattered-isles',[
 milestone('ramoa','Ramoa','Após a barreira de Goroma, atravessar o vulcão e o túnel dos mortos-vivos até Ramoa.'),
 milestone('talahu','Talahu','Cumprir a etapa dos quatro cogumelos e confirmar a passagem para Talahu.',('talahu-medusa-serpent',)),
 milestone('malada','Malada','Confirmar a rota e o portal para Malada nas Forbidden Islands.'),
 milestone('kharos','Kharos','Percorrer a passagem ao sul de Malada e confirmar a chegada a Kharos.'),
 milestone('citadel','Ferumbras Citadel','Obter a autorização de Zoltan e conferir o portal da cidadela.')],
 'Cada ilha e a cidadela têm liberações próprias. A autorização de Zoltan não paga entradas futuras: a cidadela custa 500 gold por entrada. Não garante a invasão de Ferumbras. Confira também Fire from the Earth antes de cruzar o vulcão.')
extend('bigfoots-burden',[
 milestone('recruitment','Recrutamento · Crystal Grounds','Concluir os seis testes e liberar as tarefas iniciais.',('gnomegate-crystal-grounds',)),
 milestone('rank-one','Rank I · Truffels Garden','Atingir 30 pontos de reputação e confirmar os teleportes das tarefas.',('gnomegate-truffels-garden',)),
 milestone('rank-two','Rank II · Gnomebase Alpha','Atingir 120 pontos e confirmar Gnomebase Alpha; exige Premium.',('gnomebase-mushroom-gardens','gnomebase-golem-workshop'))])
extend('dangerous-depths',[
 milestone('hub','Gnome Deep Hub · áreas de tasks','Chegar a Gnome Deep Hub e confirmar os caminhos de Gnomal Warming, Ordnance e Uncharted Territory.',('gnome-deep-hub-ravenous-lava-lurkers',))],
 'Áreas de tarefas e Warzones são acessos distintos. As Warzones consomem pontos para uma janela de oito horas; o checklist não acompanha esse prazo, saldo, dispositivos ou cooldown. As rotas do hub têm lava e desabamentos perigosos.')
extend('grimvale',[
 milestone('feroxa','Preparação para Feroxa','Ajudar Maeryn com os 50 abates e preparar as armadilhas de prata; confirmar a elegibilidade.',bosses=('Feroxa',)),
 milestone('lion-beasts','Lion Sanctum · quatro guardiões','Cumprir o ritual do santuário e confirmar a porta das quatro bestas.',bosses=('Katex Blood Tongue','Yirkas Blue Scales','Srezz Yellow Eyes','Utua Stone Sting')),
 milestone('moon-symbols','Oskayaat · Moon Symbols','Resolver os símbolos lunares e confirmar a etapa com Niral.'),
 milestone('ritual','Oskayaat · Ancient Ritual','Completar o sacrifício e tocar os dois instrumentos no altar durante a noite.'),
 milestone('city-doors','Oskayaat · portas internas','Reportar o ritual e, após 20 horas, confirmar Curse Under Control e as portas com Niral.')])
next(q for q in QUESTS if q['slug']=='within-tides')['dependencies'].append('lost-brother:report')


# Hunting access is independent of the faction's final trading reward.
for slug,source,stages in (
 ('djinn-blue','https://tibia.gg/en/wiki/the-djinn-war-marid-faction',[
  milestone('enemy-tower','Caçar em Mal’ouquah','Aceitar a investigação do espião com Fa’hradin na missão 2 e confirmar a porta secreta da fortaleza inimiga.',('malouquah-green-djinns',)),
  milestone('yalahar','Yalahar · Efreet Territory','Confirmar a passagem da facção Marid para a área hostil de Green Djinns e Efreets em Yalahar. A task de Gabel é opcional.',('yalahar-efreet-territory',))]),
 ('djinn-green','https://tibia.gg/en/wiki/the-djinn-war-efreet-faction',[
  milestone('enemy-tower','Caçar em Ashta’daramai','Avançar The Tear of Daraman e confirmar a entrada secreta da fortaleza inimiga.',('ashtadaramai-blue-djinns',)),
  milestone('yalahar','Yalahar · Marid Territory','Confirmar a passagem da facção Efreet para a área hostil de Blue Djinns e Marids em Yalahar. A task de Malor é opcional.',('yalahar-blue-djinns',))]),
):
 extend(slug,stages)
 entry=next(q for q in QUESTS if q['slug']==slug)
 entry['categories']=['hunts','qol'];entry['source_url']=source
 entry['notes']+=' Caça na fortaleza inimiga, passagem de Yalahar e comércio são confirmações separadas. A facção aliada não é a fauna da caça. A task repetível e seu boss não são liberados por estes marcos.'


# The tower journey is permanent; the portal and Raging Mage eligibility are not.
extend('new-frontier',[
 milestone('mage-tower','Mage’s Tower · missão 2','Concluir a missão 2 de The New Frontier e confirmar a rota até a torre de Zao.',('another-dimension-yielothax',),('Raging Mage',))])
next(q for q in QUESTS if q['slug']=='threatened-dreams')['completion_uses_saved_milestones']=True

# Rattica: prerequisites and optional access are separate manual confirmations.
QUESTS += (quest('i-smell-a-rat','I Smell a Rat · Rattica',['hunts','bosses','qol'],None,200,'https://www.tibiawiki.com.br/wiki/I_Smell_a_Rat_Quest',[
 milestone('musk','Disfarce e entrada nos esgotos','Ouvir Walton; comprar Musk Catcher com Gorn por 100 gp; coletar odores de Rat, Cave Rat e Mutated Rat; passar pela água do esgoto e usar Pick ou Secret Agent Tool na pedra.'),
 milestone('rattica','Labirinto e Rattica','Concluir o labirinto com Ratcket e confirmar a chegada a Rattica. Labyrinth Voucher permite tentar novamente sem o cooldown.',('rattica-outskirts','rattica-underbelly','rattica-warrens')),
 milestone('ratvice','Pesquisa de Paratcelsus','Ler os sete Piece of Ratvice e falar com Paratcelsus. Os documentos são objetos do cenário, não loot para carregar.'),
 milestone('ratlantis','Ratlantis e Socrates','Interagir com Ratstorative Potion, fechar as quatro válvulas ao mesmo tempo e entrar em dupla em Ratlantis. Obter Ancient Key de Angry Crab ou Hungry Shark, abrir a passagem e libertar Socrates; a poção não vira item no inventário.'),
 milestone('temple','Temple of Greed','Confirmar com Socrates a entrada do templo e os portais dos aristocratas.',bosses=('Ratasha','Rathilda','Rathena')),
 milestone('aristocrats','Os três aristocratas','Derrotar Ratasha, Rathilda e Rathena. Usar os portais roxos para recolher os baús.',bosses=('The Greedking',)),
 milestone('greedking','Rattila e The Greedking','Enfrentar a fase de Rattila e derrotar The Greedking; conferir os baús e retornar a Walton. Rattila não é uma entrada própria no Bosstiary.'),
 milestone('greater-hex','Greed Dimension · Greater Hex','Derrotar The Greedking com três Hexes ativos e confirmar o acesso individual com Avarice à Greed Dimension.',('greed-dimension',)),
 milestone('ratcket','Atalho e utilidades de Ratcket','Opcional: confirmar o atalho por 30 Greed Marks e a troca de Cheese of Rot, Cheese of Plague e Cheese of Pestilence por Wheel of Cheese. Greed Marks é saldo de quest, não item físico.')],
 notes='Premium. Encontros e alavancas exigem dupla. Level recomendado de preparo, não requisito confirmado: as fontes divergem entre 100 e 150 para início; a referência BR indica 150 sem preencher o campo de level obrigatório. Bosses têm cooldown de 20 horas e limite de 10 minutos. Greed Dimension e atalho de Ratcket são confirmações separadas. Greed Monger concede recompensas aleatórias; não há promessa de lucro.',
 level_note='Preparação sugerida: 200+ em dupla. Requisitos de portas devem ser confirmados no jogo; level não garante segurança.'),)

next(q for q in QUESTS if q['slug']=='i-smell-a-rat')['reviewed_at']='2026-12-22'
from app.services.quest_expansion import expand_quests,ROUTES
QUESTS=expand_quests(QUESTS)
BY_SLUG={entry['slug']:entry for entry in QUESTS}
MILESTONES={f"{q['slug']}:{m['slug']}":(q,m) for q in QUESTS for m in q['milestones']}
SPOT_REQUIREMENTS={}
BOSS_REQUIREMENTS={}
for q in QUESTS:
    for m in q['milestones']:
        key=f"{q['slug']}:{m['slug']}"
        for slug in m['spots']:SPOT_REQUIREMENTS.setdefault(slug,[]).append(key)
        for name in m['bosses']:BOSS_REQUIREMENTS.setdefault(name.casefold(),[]).append(key)
SPOT_REQUIREMENTS['tyrsung-jotunar'].append('barbarian-test:buddel')
# Deep Banuta requires the initial Ape City entrance in addition to the later route.
for slug in ('deeper-banuta','banuta-floor-6-guardians','banuta-floor-8-souleaters'):
    SPOT_REQUIREMENTS[slug].append('ape-city:banuta')

# These routes include separately gated locations and the completed Order investigations.
SPOT_REQUIREMENTS['dream-courts-summer'].append('threatened-dreams:feyrist')
SPOT_REQUIREMENTS['dream-courts-winter'].extend(['ice-islands:tyrsung','barbarian-test:buddel'])
BOSS_REQUIREMENTS['drume'].extend(['order-falcon:investigation','order-cobra:investigation'])

# The island alone does not grant its gated routes.
SPOT_REQUIREMENTS['laguna-islands-tortoises'].append('shattered-isles:meriana')
SPOT_REQUIREMENTS['nargor-undead-cave-ghosts'].append('shattered-isles:meriana')
for slug in ('goroma-cults','goroma-hellgorge-fire-devils'):
    SPOT_REQUIREMENTS[slug].extend(['shattered-isles:goroma','shattered-isles:meriana'])
SPOT_REQUIREMENTS['the-wreckoning-pirats'].extend(['pirates-tail:rascacoon','pirates-tail:tentugly'])
BOSS_REQUIREMENTS["tentugly's head"].append('pirates-tail:rascacoon')
BOSS_REQUIREMENTS['ratmiral blackwhiskers'].extend(['pirates-tail:rascacoon','pirates-tail:tentugly'])

# Hunt entry is distinct from its boss progression.
BOSS_REQUIREMENTS['the false god'].append('cults-tibia:minotaurs')
BOSS_REQUIREMENTS['lady tenebris'].append('forgotten-knowledge:death')
BOSS_REQUIREMENTS['lloyd'].append('forgotten-knowledge:energy')
for name in ('eradicator','outburst'):
    BOSS_REQUIREMENTS[name].extend(['heart-destruction:ankrahmun','heart-destruction:zao','heart-destruction:svargrond'])

# Sister Hetai needs the sealed-door route in addition to the Wanted ritual.
BOSS_REQUIREMENTS['sister hetai'].append('kilmaresh:masks')

# Regional entry and later boss progress remain separate.
BOSS_REQUIREMENTS['mitmah vanguard'].extend(['galthen-city-gold:iksupan','galthen-city-gold:sacred-waters'])
BOSS_REQUIREMENTS['timira the many-headed'].append('within-tides:marapur')

# Initial access and the final Godbreaker delivery must be confirmed separately.
for name in ('zugurosh','madareth','latrivan','golgordan','annihilon','hellgorak'):
    BOSS_REQUIREMENTS[name].append('inquisition:forge')
for name in ('plagirath','zamulosh','mazoran','razzagorn','ragiaz','tarbaz','shulgrax'):
    BOSS_REQUIREMENTS[name].append('ferumbras-ascension:entry')
BOSS_REQUIREMENTS['ferumbras mortal shell'].extend(['ferumbras-ascension:entry','ferumbras-ascension:godbreaker'])

# Optional Earth Portal is not a prerequisite of the walking route to Thorn Knight.
BOSS_REQUIREMENTS['melting frozen horror'].append('forgotten-knowledge:ice')
BOSS_REQUIREMENTS['soul of dragonking zyrtarch'].append('forgotten-knowledge:fire')
BOSS_REQUIREMENTS['the time guardian'].append('forgotten-knowledge:holy')

# The regular hunting grounds do not imply the later trial or boss access.
BOSS_REQUIREMENTS['ravenous hunger'].append('cults-tibia:barkless')
BOSS_REQUIREMENTS['the souldespoiler'].append('cults-tibia:misguided')
BOSS_REQUIREMENTS['the sandking'].append('cults-tibia:life')
BOSS_REQUIREMENTS['essence of malice'].append('cults-tibia:humans')
BOSS_REQUIREMENTS['the source of corruption'].append('cults-tibia:arts')

# Arena availability rotates; these flags record route access, never the active daily boss.
for name in ('plagueroot','malofur mangrinder','maxxenius','alptramun','izcandar the banished'):
    BOSS_REQUIREMENTS[name].extend(['dream-courts:labyrinth','dream-courts:seven-keys'])
BOSS_REQUIREMENTS['the nightmare beast'].extend(['dream-courts:labyrinth','dream-courts:seven-keys','dream-courts:arena'])

# Explicit permanent checkpoints; transient conditions are reported separately.
SPOT_REQUIREMENTS['isle-of-the-kings-catacombs'].append('white-raven:passage')
SPOT_REQUIREMENTS['beregar-furious-trolls'].extend(['beregar:city','beregar:going-down'])
SPOT_REQUIREMENTS['talahu-medusa-serpent'].extend(['shattered-isles:volcano','shattered-isles:ramoa'])
for name in ('lokathmor','mazzinor','ghulosh','gorzindel','the scourge of oblivion'):
    BOSS_REQUIREMENTS[name].extend(['order-falcon:investigation',*[f'secret-library:{key}' for key in ('liquid-death','museum','lament','defiances','isle')]])
BOSS_REQUIREMENTS['the scourge of oblivion'].append('secret-library:library')
for name in ('count vlarkorth','lord azaram','duke krule','earl osam','sir baeloc','sir nictros','king zelos'):
    BOSS_REQUIREMENTS[name].append('grave-danger:start')
BOSS_REQUIREMENTS['king zelos'].append('grave-danger:graves')
BOSS_REQUIREMENTS['megasylvan yselda'].extend(['galthen-lost-queen:crypt','galthen-lost-queen:forest'])
SPOT_CONDITIONS={'drowned-library':['Abre somente no estágio 2 de Dark Disintegration; confira o estado atual do mundo.']}
BOSS_CONDITIONS={name:['Exige estágio 3, boss disponível no server save e qualificação pessoal por dez caixas de coral no estágio 2 do ciclo. A entrada é consumível; confira no jogo.'] for name in ('tanjis','obujos','jaul')}
BOSS_CONDITIONS['feroxa']=['Disponível no evento de lua cheia; confira a abertura do portal e leve as armadilhas de prata.']
for name in ('the baron from below','the count of the core','the duke of the depths'):
    BOSS_CONDITIONS[name]=['A entrada da Warzone depende de pontos e janela de oito horas; confira o prazo e o cooldown no jogo.']
for slug in ('warzone-4','warzone-5','warzone-6'):
    SPOT_CONDITIONS[slug]=['O acesso consome pontos e vale por oito horas; confira o saldo e o prazo no jogo.']

for name in ('katex blood tongue','yirkas blue scales','srezz yellow eyes','utua stone sting'):
    BOSS_REQUIREMENTS[name].append('grimvale:lion-ring')

# Confirmed throne routes do not predict the appearance of these rare bosses.
for key,name in (('verminor','the plasmother'),('infernatil','the imperor'),('tafariel','mr. punish'),('pumin','the handmaiden'),('apocalypse','massacre'),('bazir','countess sorrow'),('ashfalor','dracola')):
    BOSS_REQUIREMENTS[name]=[f'pits-inferno:{key}']
    BOSS_CONDITIONS[name]=['Boss raro do respectivo selo; concluir a quest não garante que esteja presente.']

# Muggy Plains uses Mission 8, not the later arena or its level gate.
for slug in ('muggy-plains-rice-fields-caimans','muggy-plains-stampor-cave'):
    SPOT_REQUIREMENTS[slug]=['new-frontier:muggy-plains']
SPOT_REQUIREMENTS['yalahar-blue-djinns'].append('way-yalahar:city')
SPOT_REQUIREMENTS['yalahar-efreet-territory'].append('way-yalahar:city')
SPOT_CONDITIONS['seacrest-grounds-west-serpents']=['Confira The Fire-Feathered Serpent: durante a world change, as serpentes são substituídas por Renegade Quaras.']
# The permanent island route never implies that the seasonal raid is active.
SPOT_REQUIREMENTS['lightbearer-forbidden-lands']=['ape-city:forbidden']
SPOT_REQUIREMENTS['lightbearer-ramoa']=['shattered-isles:meriana','shattered-isles:goroma','shattered-isles:volcano','shattered-isles:ramoa']
for slug in ('lightbearer-forbidden-lands','lightbearer-ramoa'):
    SPOT_CONDITIONS[slug]=['Exclusivo de The Lightbearer. Confira o evento e o estado dos basins; acendê-los não garante a invasão.']

# Only the city journey is mandatory here; central quarter gates are optional shortcuts.
for slug in ('yalahar-mutated-quarter','yalahar-alchemist-blobs','yalahar-factory-golems','yalahar-factory-war-golems','yalahar-factory-beggars','yalahar-cemetery','yalahar-cemetery-corrupted','yalahar-sunken-quarter','yalahar-grim-reapers'):
    SPOT_REQUIREMENTS[slug]=['way-yalahar:city']

# Initial Weretiger grounds are before the six-mosaic Fog Portal.
SPOT_REQUIREMENTS['oskayaat-undercity-weretigers']=['grimvale:oskayaat']

# World-state availability is useful even where no personal quest gate is mapped.
# Sources: https://tibia.gg/en/wiki/nomads-mini-world-change
#          https://tibia.gg/en/wiki/the-lightbearer
for slug in ('nomads-blue-shadow-tomb-camp','nomads-blue-tarpit-tomb-camp','nomads-blue-ancient-ruins-camp'):
    SPOT_CONDITIONS[slug]=['Nomads não está ativa todos os dias. Apenas um dos quatro acampamentos aparece por vez; confirme este ponto no deserto.']
for suffix in ('drefia','formorgar','dwacatra','tarpit-tomb','magician-quarter','hero-cave','forbidden-lands','plains-of-havoc','hellgate','ramoa'):
    SPOT_CONDITIONS[f'lightbearer-{suffix}']=['Exclusivo de The Lightbearer, de 11 a 15 de novembro. Confira o evento e os basins; acender a tocha não garante invasão.']
SPOT_CONDITIONS['lightbearer-dwacatra'].append('Leve a Key 3802 para a entrada convencional da prisão.')
SPOT_REQUIREMENTS['lightbearer-magician-quarter']=['way-yalahar:city']

# Reviewed world-state conditions; none of these claims the world is currently active.
# Sources: https://tibia.gg/en/wiki/the-mages-tower-world-change
# https://tibia.gg/en/wiki/horse-station-world-change
# https://www.tibiawiki.com.br/index.php?title=Lake_Equivocolao
# https://tibia.gg/en/wiki/fury-gates-mini-world-change
# https://tibia.gg/en/wiki/furyosa
SPOT_CONDITIONS['another-dimension-yielothax']=['Confirme o portal de Mage’s Tower. Após a morte de Raging Mage, ele se fecha em cinco minutos; acesso à região não garante a entrada.']
BOSS_CONDITIONS['raging mage']=['Exige a fase de Raging Mage e 250 Yielothaxes pessoais válidos para essa participação. Acertar o boss reinicia essa contagem; o checklist não acompanha esse saldo nem o estado do mundo.']
SPOT_CONDITIONS['thais-horse-station-loose-horses']=['Disponível quando os cavalos de Horse Station estão soltos. Wild Horse é uma aparição separada e não é garantido pelos cavalos comuns.']
SPOT_CONDITIONS['lake-equivocolao-dirty-bog-frogs']=['Esta composição corresponde ao lago sujo em Twisted Waters. Confira o estado atual com Yawno ou um guia antes de ir.']
SPOT_CONDITIONS['lake-equivocolao-clean-filth-toads']=['Esta composição corresponde ao lago limpo em Twisted Waters. Não some a composição do lago sujo ao mesmo circuito; confira com Yawno ou um guia.']
SPOT_CONDITIONS['fury-hell-gates']=['Confirme a cidade com Fury Gate ativo. Exige Premium, promotion e nível 60+. Postman serve à mailbox e não é requisito da hunt.']
BOSS_CONDITIONS['furyosa']=['Exige acesso ao Fury Dungeon e a aparição rara de Furyosa. Um Fury Gate aberto não garante que o boss esteja presente.']

# Remaining curated world-dependent hunts. Conditions describe what to check in game,
# never a live world-state lookup or a permanent character achievement.
SPOT_CONDITIONS.update({
 'hive-main-structure':[
  'O estágio de War Against the Hive determina quais torres e setores estão abertos; confira com um guia.',
  'As salas de recompensa atrás de Hive Gates exigem feromônio pessoal de Orockle: custa 50 favour e dura uma semana. Isso é separado da abertura global das torres.'],
 'poacher-lair':['Poacher Caves alterna entre animais, caçadores e lobos espectrais. Gloom Wolf e Ghost Wolf pertencem à fase dos lobos; Boar pertence à dos animais.'],
 'femor-hills-woodland-bestiary':['Overhunting pode retirar os White Deer da região. As outras espécies deste circuito não são todas exclusivas dessa mudança de mundo.'],
 'shadowthorn-thornfire-firestarters':['Confira se Shadowthorn está em chamas durante Thornfire. Libertar os prisioneiros só muda a vila após o server save; esta opção não representa os Firestarters presos.'],
 'ankrahmun-desert-honour-guards':['Honour Guards no deserto dependem da maldição espalhada após a derrota de Horestis. Confirme a fase com um guia; não é preciso participar da luta para caçá-los.'],
 'nightmare-isles-bestiary':['A entrada muda entre os pontos da Nightmare Isles Mini World Change. Confira a localização atual nas mensagens ou com um guia; não é um evento anual.'],
 'greenshore-insectoid-invasion':['Insectoid Scouts dependem da Insectoid Invasion em Greenshore. A atividade dos jogadores pode encerrar a invasão; confira a presença antes de viajar.'],
 'horestis-tomb-squidgy-slimes':['A composição da tumba varia com The Mummy’s Curse. Confirme a presença de Squidgy Slimes naturais; cópias invocadas por Slimes não são alternativa para o bestiário.'],
 'edron-demonwar-crypt':['Demon Wars altera a ocupação das torres. Lords e Princes dependem do avanço da facção; não conte com todas as variantes ao mesmo tempo. Confira com um guia.'],
 'chyllfroest-lost-world-deep':['Acesso sazonal de 1º de abril a 1º de maio para Premium. Fora da temporada, este circuito fica inacessível. Domar Ursagrodon não é requisito para a caça.'],
 'horestis-tomb-curse-active':['Esta composição corresponde à maldição da tumba. Confira o estágio com An Ancient Priest ou um guia; não some esta fauna à opção de Squidgy Slimes.'],
})
BOSS_CONDITIONS['horestis']=[
 'O mundo precisa ter quebrado os cinco Ornate Canopic Jars para abrir a câmara.',
 'É preciso uma chance pessoal obtida ao quebrar um jarro. Cada jarro quebrado concede uma entrada; o checklist não controla esse saldo nem garante o portal ativo.']

# Sweet Dreams uses other quests' bosses; never gate those bosses behind its delivery.
BOSS_REQUIREMENTS['kroazur'].append('threatened-dreams:feyrist')
BOSS_REQUIREMENTS['sugar daddy'].extend(['threatened-dreams:feyrist','threatened-dreams:dream-true','threatened-dreams:candia'])

for slug in ('candia-chocolate-mines','candia-dessert-dungeons'):
    SPOT_REQUIREMENTS[slug].append('threatened-dreams:feyrist')

# Daily alternatives share an entrance, but do not share simultaneous availability.
SPOT_CONDITIONS['forsaken-mine-rorcs']=['Mini World Change Forsaken: confirme esta variante no jogo após o server save. As outras três composições não estão disponíveis ao mesmo tempo.']
SPOT_CONDITIONS['forsaken-mine-forest-furies']=['Mini World Change Forsaken: confirme esta variante no jogo após o server save. As outras três composições não estão disponíveis ao mesmo tempo.']
SPOT_CONDITIONS['forsaken-mine-cyclopes']=['Mini World Change Forsaken: confirme esta variante no jogo após o server save. As outras três composições não estão disponíveis ao mesmo tempo.']
SPOT_CONDITIONS['forsaken-mine-lost-dwarves']=['Mini World Change Forsaken: confirme esta variante no jogo após o server save. As outras três composições não estão disponíveis ao mesmo tempo.']

# Travel to Yalahar is separate from the optional quarter gate shortcuts.
for slug in ('yalahar-magician-research-centre','yalahar-arena-ground','yalahar-arena-upper','yalahar-zoo-exterior','yalahar-zoo-elevated'):
    SPOT_REQUIREMENTS[slug]=['way-yalahar:city']


# Access conditions for the source-labelled hunt expansion. These do not infer completion.
import json as _hunt_json
from pathlib import Path as _HuntPath
_hunt_expansion=_hunt_json.loads((_HuntPath(__file__).resolve().parents[1]/'data/hunt_spot_expansion.json').read_text(encoding='utf-8'))
for _row in (*_hunt_expansion['spots'],*_hunt_expansion['updates']):
    if _row.get('requirements'):
        SPOT_REQUIREMENTS.setdefault(_row['slug'],[]).extend(r for r in _row['requirements'] if r not in SPOT_REQUIREMENTS.get(_row['slug'],[]))
    if _row.get('conditions'):
        SPOT_CONDITIONS.setdefault(_row['slug'],[]).extend(_row['conditions'])


# Regional entry does not confirm every later mission or boss victory.
for spot in ('norcferatu-fortress','norcferatu-dungeons'):
    SPOT_REQUIREMENTS[spot].append('blood-brothers:vengoth')
for spot in ('book-world-chapter-ii','book-world-chapter-iii','book-world-chapter-iv'):
    SPOT_REQUIREMENTS[spot].append('between-lines:entry')
SPOT_REQUIREMENTS['marapur-asura-citadel'].extend(['within-tides:story-complete','grimvale:city-doors'])
for name in ('murcion','vemiath','chagorz','ichgahal','bakragore'):
    BOSS_REQUIREMENTS[name].append('rotten-blood:vestibule')
    BOSS_CONDITIONS[name]=['Confira as Rotten Charges e a qualificação do ciclo, além do cooldown. Taints e vitórias podem ser consumidas ou perdidas; o checklist não controla esse estado.']
for name in ('rakesh moonfang','the moonsnow magnolia'):
    BOSS_REQUIREMENTS[name].extend(['shards-broken-moon:entrance','within-tides:story-complete','grimvale:city-doors'])
BOSS_REQUIREMENTS['vladrukh'].extend(['bloody-tusks:mist','bloody-tusks:dungeons','bloody-tusks:ritual','blood-brothers:vengoth'])
BOSS_REQUIREMENTS['the pale worm'].append('feaster-souls:zarganash')

# 20 Years a Cook: entrance checkpoints are separate from machine completion,
# outfit collection and boss victories. Source: tibia.gg/en/wiki/20-years-a-cook.
for name in ('maliz','vengar','bruton','greedok','vilear','crultor','despor','dragon pack'):
    BOSS_CONDITIONS[name]=['Confirme o acesso e a disponibilidade da sala de The Dragon Hoard, além da equipe e da ordem dos dragões. O marco de entrada não registra vitórias nem controla cooldowns.']

# Reviewed routes: regional travel never implies later boss rooms or victories.
for name,keys in ROUTES['boss_requirements'].items():
    BOSS_REQUIREMENTS.setdefault(name,[]).extend(keys)
for slug,keys in ROUTES['spot_requirements'].items():
    SPOT_REQUIREMENTS.setdefault(slug,[]).extend(keys)
for slug,conditions in ROUTES['spot_conditions'].items():
    SPOT_CONDITIONS.setdefault(slug,[]).extend(conditions)
for name,conditions in ROUTES['boss_conditions'].items():
    BOSS_CONDITIONS.setdefault(name,[]).extend(conditions)
