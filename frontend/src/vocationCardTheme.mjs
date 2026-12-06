const themes={
 knight:{index:0,bg:'#19191e',panel:'#29252b',border:'#62444d',accent:'#e48c98',muted:'#c9bac1',title:'#fff4ed'},
 paladin:{index:1,bg:'#191e17',panel:'#293025',border:'#686344',accent:'#e3c780',muted:'#c6c8b4',title:'#fff9e8'},
 sorcerer:{index:2,bg:'#1d1727',panel:'#30263e',border:'#665078',accent:'#cfabf1',muted:'#c9bbd8',title:'#faf3ff'},
 druid:{index:3,bg:'#142321',panel:'#203733',border:'#42665c',accent:'#90d6bf',muted:'#b4ceca',title:'#effff7'},
 monk:{index:4,bg:'#202116',panel:'#33372a',border:'#696548',accent:'#e1c279',muted:'#cdccba',title:'#fff8e7'},
 unknown:{index:null,bg:'#14231c',panel:'#1d3126',border:'#3b5545',accent:'#b5d994',muted:'#b4c7b9',title:'#f4f5ed'}
};
export function vocationCardTheme(vocation){const name=String(vocation??'').trim().replace(/\s+/g,' ').toLowerCase();const family=({'knight':'knight','elite knight':'knight','paladin':'paladin','royal paladin':'paladin','sorcerer':'sorcerer','master sorcerer':'sorcerer','druid':'druid','elder druid':'druid','monk':'monk','exalted monk':'monk'})[name]??'unknown';return {...themes[family],family};}

export function vocationAvatar(vocation,gender){const theme=vocationCardTheme(vocation);return theme.index!==null&&(gender==='male'||gender==='female')?{column:theme.index,row:gender==='female'?1:0,label:gender==='female'?'feminino':'masculino'}:null;}
