export const workspacePages=['dashboard','journey','bestiary','classes','bosstiary','evolution','hunt-objectives','boss-objectives','hunt-history','quests','market','item-catalog','world-board','today','world-map','preferences','faq','collector-monitor','live-hunt','bounties','blessings','charms','letters','profiles'];
export function parseWorkspaceRoute(hash){
 if(hash.startsWith('#community')){const match=hash.match(/^#community(?:\/character\/(\d+))?$/);return match?{page:'profiles',profileId:match[1]?Number(match[1]):undefined}:null;}
 if(hash.startsWith('#map='))return{page:'world-map'};
 if(!hash||hash==='#')return{page:'dashboard'};
 const match=hash.match(/^#\/([a-z-]+)(?:\/([a-z0-9-]+))?$/);if(!match||!workspacePages.includes(match[1]))return null;
 if(match[2]&&match[1]!=='quests')return null;
 return{page:match[1],questSlug:match[1]==='quests'?match[2]:undefined};
}
export function workspaceHash({page,questSlug,profileId}){
 if(page==='profiles')return profileId?`#community/character/${profileId}`:'#community';
 if(!workspacePages.includes(page))return '#/dashboard';
 return '#/'+page+(page==='quests'&&questSlug&&/^[a-z0-9-]+$/.test(questSlug)?'/'+questSlug:'');
}
export function setWorkspaceRoute(route,{replace=false}={}){
 const hash=workspaceHash(route);if(window.location.hash===hash)return;
 // Save only navigation coordinates; drafts and account data never enter the URL.
 window.history.replaceState({...window.history.state,trackerScroll:window.scrollY},'');
 const url=window.location.pathname+window.location.search+hash;
 window.history[replace?'replaceState':'pushState']({trackerScroll:0},'',url);
 window.dispatchEvent(new CustomEvent('tracker:route-written',{detail:route}));
}
