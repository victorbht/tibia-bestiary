export type NavItem={id:string;label:string;icon:string;needsCharacter?:boolean;onlineOnly?:boolean;adminOnly?:boolean;adminWhenOnline?:boolean;keywords?:string};
export type NavGroup={id:string;label:string;icon:string;items:NavItem[];onlineOnly?:boolean;adminOnly?:boolean};
export const navigation:NavGroup[]=[
 {id:'progress',label:'Progresso',icon:'shield',items:[
  {id:'journey',label:'Minha jornada',icon:'target',needsCharacter:true,keywords:'objetivo principal próximos passos favoritos quests cosméticos equipamento'},
  {id:'bestiary',label:'Bestiary',icon:'shield',keywords:'bestiário bestiario criaturas monstros echo charm'},
  {id:'classes',label:'Progresso por classe',icon:'chart'},
  {id:'bosstiary',label:'Bosstiary',icon:'trophy',keywords:'bosstiário bosstiario boss bosses pontos'},
  {id:'evolution',label:'Evolução e metas',icon:'chart',needsCharacter:true,keywords:'gráficos kills válidas diária streak sequência'},
  {id:'achievements',label:'Minhas conquistas',icon:'star',onlineOnly:true,keywords:'badges medalhas'},
 ]},
 {id:'hunts',label:'Hunts e tarefas',icon:'swords',items:[
  {id:'hunt-import',label:'Registrar hunt',icon:'upload',needsCharacter:true,keywords:'analyser importar sessão'},
  {id:'live-hunt',label:'Monitor ao vivo (experimental)',icon:'chart',needsCharacter:true,keywords:'captura ocr tela auxiliar streamdeck xp experiência'},
  {id:'hunt-history',label:'Histórico de hunts',icon:'history',needsCharacter:true},
  {id:'quests',label:'Quests e acessos',icon:'book',needsCharacter:true,keywords:'quest checklist acesso missões cosméticos outfit addons montarias rashid djinn postman feyrist vengoth banuta zao warzone'},
  {id:'hunt-objectives',label:'Objetivos e planejador',icon:'target',needsCharacter:true,keywords:'respawn locais spots favoritos'},
  {id:'boss-objectives',label:'Objetivos de bosses',icon:'trophy',needsCharacter:true,keywords:'favoritos próximos estágios'},
  {id:'bounties',label:'Bounties e Talismã',icon:'target',needsCharacter:true,keywords:'bounty ranking densidade dificuldade pontos talisman'},
  {id:'weekly',label:'Weekly tasks',icon:'target',needsCharacter:true,keywords:'semanal tarefas'},
  {id:'paw-fur',label:'Paw and Fur',icon:'paw',needsCharacter:true,keywords:'grizzly adams task quest'},
 ]},
 {id:'world',label:'Mundo de Tibia',icon:'map',items:[{id:'market',label:'Mercado',icon:'chart',needsCharacter:true,keywords:'preços cotações compra venda histórico ativos gp tc mundos valor market tibia coin gold token silver token'},{id:'world-board',label:'World Board',icon:'users',onlineOnly:true,keywords:'world changes mini mudanças mundo quadro comunidade yasir'},{id:'today',label:'Hoje em Tibia',icon:'clock',keywords:'boostados rashid criatura boss dia'},{id:'world-map',label:'Mapa interativo',icon:'map',keywords:'mapa cidades regiões andares localização coordenadas respawn'}]},
 {id:'tools',label:'Itens e ferramentas',icon:'archive',items:[
  {id:'item-catalog',label:'Catálogo de itens',icon:'archive',keywords:'equipamentos drops criaturas boss quests usos imbuements produtos banco dados'},
  {id:'loot',label:'Itens coletados',icon:'archive',needsCharacter:true,keywords:'loot npc market djinn rashid'},
  {id:'charms',label:'Charm Planner',icon:'sparkles',needsCharacter:true,keywords:'charm pontos major minor echoes planejar'},
  {id:'blessings',label:'Calculadora de Blessings',icon:'shield',keywords:'bless henricus henricus inquisition preço bênçãos'},
  {id:'imbuements',label:'Comparar imbuements',icon:'sparkles',keywords:'scroll gold token calculadora custo'},
  {id:'party-share',label:'Exp share',icon:'calculator',keywords:'party grupo experiência exp níveis compartilhar calculadora share xp'},
  {id:'letters',label:'Letters de hunt',icon:'mail',keywords:'carta letter cartas fila next ascii praga ek party cave livre copiar'},
  {id:'stamina',label:'Calcular stamina',icon:'clock',keywords:'tempo recuperação calculadora'},
 ]},
 {id:'community',label:'Comunidade',icon:'users',items:[
  {id:'profiles',label:'Perfis e comparação',icon:'users',onlineOnly:true},
  {id:'ranking',label:'Ranking',icon:'chart',onlineOnly:true},
  {id:'challenges',label:'Desafios (beta)',icon:'trophy',onlineOnly:true},
  {id:'bazaar',label:'Comparar Bazar (beta)',icon:'users',needsCharacter:true,keywords:'bazaar leilão'},
 ]},
 {id:'data',label:'Personagens e dados',icon:'user',items:[
  {id:'equipment',label:'Equipamentos e proteção',icon:'shield',needsCharacter:true,keywords:'set conjunto armadura defesa resistência itens imbuements'},
  {id:'characters',label:'Gerenciar personagens',icon:'user',keywords:'main principal trocar editar criar excluir vocação'},
  {id:'offline-import',label:'Importar progresso offline',icon:'upload',onlineOnly:true,keywords:'json backup'},
  {id:'export',label:'Exportar ficha completa',icon:'download',needsCharacter:true,keywords:'backup baixar'},
  {id:'changes',label:'Alterações e recuperação',icon:'undo',needsCharacter:true,keywords:'desfazer restaurar'},
  {id:'sync',label:'Sincronizar catálogo',icon:'database',adminWhenOnline:true,keywords:'atualizar criaturas'},
 ]},
 {id:'preferences',label:'Configurações',icon:'settings',items:[
  {id:'preferences',label:'Aparência e privacidade',icon:'settings',keywords:'tema claro escuro sistema preferências visibilidade badges instalar aplicativo pwa offline'},
 ]},
 {id:'help',label:'Ajuda',icon:'help',items:[
  {id:'faq',label:'Perguntas frequentes',icon:'help',keywords:'faq dúvidas ajuda tutorial como funciona privacidade importar'},
 ]},
 {id:'admin',label:'Administração',icon:'settings',adminOnly:true,items:[
  {id:'collector-monitor',label:'Monitor de coleta',icon:'chart',adminOnly:true,keywords:'coletor terminal rodadas cobertura erros preços sincronização'},
  {id:'market-collectors',label:'Coletores de mercado',icon:'settings',adminOnly:true,keywords:'coletor envio automático credencial preços'},
  {id:'invites',label:'Convidar usuários',icon:'userplus',adminOnly:true},
 ]},
];
export const normalizeMenuText=(value:string)=>value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
export function visibleNavigation(online:boolean,admin:boolean,query=''):NavGroup[]{
 const needle=normalizeMenuText(query);
 return navigation.filter(group=>(!group.onlineOnly||online)&&(!group.adminOnly||admin)).map(group=>({...group,items:group.items.filter(item=>(!item.onlineOnly||online)&&(!item.adminOnly||admin)&&(!item.adminWhenOnline||!online||admin)&&(!needle||normalizeMenuText(`${group.label} ${item.label} ${item.keywords||''}`).includes(needle)))})).filter(group=>group.items.length>0);
}
export function menuLocation(id:string):string[]{
 if(id==='dashboard')return ['Dashboard'];
 for(const group of navigation){const item=group.items.find(item=>item.id===id);if(item)return [group.label,item.label]}
 return ['Dashboard'];
}

// One visible destination per surface; search still reaches every function.
export const primaryNavigationIds=['journey','bestiary','bosstiary','hunt-history','market','profiles'];
export function menuSurfaces(online:boolean,admin:boolean,query=''){
 const groups=visibleNavigation(online,admin,query);
 if(normalizeMenuText(query))return {primary:[]as NavItem[],groups,utility:[]as NavItem[]};
 const all=groups.flatMap(group=>group.items),primary=primaryNavigationIds.map(id=>all.find(item=>item.id===id)).filter((item):item is NavItem=>!!item),utility=all.filter(item=>['preferences','faq'].includes(item.id));
 const direct=new Set([...primary,...utility].map(item=>item.id));
 return {primary,utility,groups:groups.map(group=>({...group,label:group.id==='community'?'Rankings e desafios':group.id==='progress'?'Evolução e conquistas':group.label,items:group.items.filter(item=>!direct.has(item.id))})).filter(group=>group.items.length)};
}
export function pageNavigation(id:string){
 const location=menuLocation(id);
 return {title:id==='dashboard'?'Dashboard':id==='profiles'?'Comunidade':id==='preferences'?'Configurações':location.at(-1)??'Dashboard',group:location.length>1?location[0]:null};
}
