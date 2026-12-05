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
 quest('threatened-dreams','Threatened Dreams',['hunts'],None,100,'https://www.tibiawiki.com.br/wiki/Threatened_Dreams_Quest',[
  milestone('feyrist','Feyrist','Concluir as etapas de Troubled Animals que liberam a viagem a Feyrist. Levar a gema adequada ao portal.',('feyrist-meadows-day','feyrist-meadows-night','feyrist-underground','feyrist-mountains','feyrist-nightmare'))],
  'Confirma o acesso à ilha; áreas e missões posteriores podem ter outras condições.',level_note='O nível obrigatório varia por etapa; não foi consolidado para esta rota.'),
 quest('blood-brothers','Blood Brothers',['hunts','bosses'],40,110,'https://www.tibiawiki.com.br/wiki/Blood_Brothers_Quest',[
  milestone('vengoth','Viagem a Vengoth','Chegar à missão 4 e confirmar a passagem com Harlow.',('vengoth-surface','vengoth-mountains')),
  milestone('castle','Rotas do castelo de Vengoth','Avançar nas missões internas e confirmar acesso à torre e ao andar desejados; a viagem à ilha não libera todas as portas.',('vengoth-southeast-tower','vengoth-southwest-tower','vengoth-northeast-tower','vengoth-northwest-tower','vengoth-north-tower'),('Boreth','Lersatio','Marziel','Arthei'))],
  'O nível recomendado é para os combates com bosses. Portas, invocações e progressão interna ainda precisam ser conferidas na fonte.'),
 quest('ape-city','The Ape City',['hunts'],0,130,'https://tibia.fandom.com/wiki/The_Ape_City_Quest',[
  milestone('forbidden','Forbidden Lands','Avançar até a etapa que autoriza a entrada nas Forbidden Lands.',('forbidden-lands-hydras','forbidden-lands-tiquanda')),
  milestone('banuta','Entrada de Deeper Banuta','Liberar o acesso nas etapas finais de The Ape City. Não confirma os pisos de Wrath of the Emperor.')]),
 quest('new-frontier','The New Frontier',['hunts'],None,110,'https://www.tibiawiki.com.br/wiki/The_New_Frontier_Quest',[
  milestone('zao','Rota de Farmine para Zao','Liberar a viagem de Farmine à superfície de Zao; cidades, muralhas e áreas internas têm progressão própria.',('zao-steppe-surface','zao-steppe-killer-caiman-cave','zao-orc-fortress-marauders'))],
  'Este marco não confirma o acesso a Razachai ou a todas as áreas de Zao.',level_note='As últimas missões têm barreiras de nível; confira a etapa específica na fonte.'),
 quest('wrath-emperor','Wrath of the Emperor',['hunts'],80,130,'https://tibia.gg/pt-br/wiki/wrath-of-the-emperor',[
  milestone('deep-banuta','Pisos profundos de Banuta','Liberar o percurso da missão Sacrament of the Snake; a entrada inicial de Banuta não confirma estes pisos.',('deeper-banuta','banuta-floor-6-guardians','banuta-floor-8-souleaters')),
  milestone('razachai','Razachai','Liberar as etapas de infiltração e o percurso correspondente em Razachai.',('zao-lizard-city','razachai-inner-sanctum-drakens'))],
  'Exige também Children of the Revolution e sua progressão de tasks. O mínimo 80 se aplica a uma porta de missão, não a todas as etapas iniciais.',('ape-city:banuta','new-frontier:zao')),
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
)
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
