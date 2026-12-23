export const letterTemplates = [
  {
    "id": "praga-ek",
    "label": "Praga de EK",
    "group": "Solo",
    "art": [
      ".     _______",
      ".    /       \\    PRAGA DE EK:",
      ".   |  X   X  |   Se sumir com",
      ".   |    ^    |   essa letter,",
      ".    \\  |||  /    vai zikar o",
      ".     '-----'     seu char!"
    ]
  },
  {
    "id": "carta-lambida",
    "label": "Carta lambida",
    "group": "Solo",
    "art": [
      ".    .-------.",
      ".   /  (@) (@) \\   NAO TOCA!",
      ".  |     ---    |  ---------",
      ".   \\   | U |  /   Carta lambida",
      ".    '-------'     pelo EK!"
    ]
  },
  {
    "id": "nao-da-xp",
    "label": "Não dá XP",
    "group": "Solo",
    "art": [
      ".    .-------.",
      ".   /  ^   ^  \\   DEIXA AI!",
      ".  |     U     |  ---------",
      ".   \\  \\___/  /   Carta nao",
      ".    '-------'    da XP nem",
      "                  paga bless!",
      ""
    ]
  },
  {
    "id": "carta-pesada",
    "label": "Carta pesada",
    "group": "Solo",
    "holderLabel": "Atual",
    "art": [
      ".      ___________",
      ".     |  CARTA    |  Pesa 5000 oz!",
      ".     |  PESADA!  |  Nao tente",
      ".     |___________|  levar embora!",
      ".       ||     ||",
      ".      _||_   _||_"
    ]
  },
  {
    "id": "de-olho",
    "label": "De olho na carta",
    "group": "Party",
    "party": "text",
    "art": [
      ". ( o.o )  ( o.o )  ( o.o )",
      ".  \\___/    \\___/    \\___/",
      "  ESTAMOS DE OLHO NA CARTA!",
      "  (Nao finge que nao viu...)"
    ]
  },
  {
    "id": "pt-pirada",
    "label": "PT Pirada",
    "group": "Party",
    "party": "roles",
    "art": [
      ". \\(@.@)/  (@_@)  \\(@o@)/",
      ".   | |     | |     | |",
      "=============================",
      "  TIRA O OLHO DA LETTER!",
      "  PT Pirada - Rivotrils",
      "-----------------------------"
    ]
  },
  {
    "id": "team-hunt",
    "label": "Team Hunt",
    "group": "Party",
    "party": "text",
    "holderLabel": "Lider",
    "separateNext": true,
    "art": [
      ".    \\/\\/\\/\\/",
      ".   |  (@) (@) |   TEAM HUNT",
      ".   |    ~~~   |   ---------",
      ".    \\ \\VVVVV/ /   Rivotrils",
      ".     '-------'"
    ]
  },
  {
    "id": "cave-livre",
    "label": "Cave livre",
    "group": "Livre",
    "free": true,
    "art": [
      ".    _",
      ".   (o o)  Boo!",
      ".   | O \\",
      ".    \\   \\",
      ".     `~~~'",
      "  [ CAVE LIVRE ]"
    ]
  }
];
const clean=value=>String(value??'').replace(/[\r\n\t]+/g,' ').trim();
export function letterRole(vocation){
 const value=String(vocation??'').toLowerCase();
 return value.includes('knight')?'EK':value.includes('druid')?'ED':value.includes('sorcerer')?'MS':value.includes('paladin')?'RP':value.includes('monk')?'MO':'';
}
export function initialLetterFields(name='',vocation=''){
 const role=letterRole(vocation);const roles={EK:'',ED:'',MS:'',RP:'',MO:''};
 if(role)roles[role]=clean(name);
 return {holder:clean(name),start:'00:00',next:'',location:'',party:'',role,roles};
}
export function buildLetter(id,fields={}){
 const template=letterTemplates.find(t=>t.id===id)??letterTemplates[0];
 if(template.free)return template.art.join('\n');
 const lines=[...template.art];
 if(template.party!=='roles')lines.push('=============================');
 if(clean(fields.location))lines.push('Local: '+clean(fields.location));
 const name=clean(fields.holder)||'Seu personagem';
 if(template.party==='roles'){
  for(const role of ['EK','ED','MS','RP'])lines.push(role+': '+clean(fields.roles?.[role]));
  if(clean(fields.roles?.MO))lines.push('MO: '+clean(fields.roles.MO));
 }else{
  const role=['EK','ED','MS','RP','MO'].includes(fields.role)?fields.role:'';
  lines.push((template.holderLabel??'Hunt')+': '+name+(template.id==='team-hunt'&&role?' ['+role+']':''));
  if(template.party==='text')lines.push('PT: '+clean(fields.party));
 }
 const start=clean(fields.start)||'00:00',next=clean(fields.next);
 if(template.separateNext)lines.push('Inicio: '+start,'Next: '+next);
 else lines.push('Inicio: '+start+' | Next: '+next);
 return lines.join('\n');
}
