import {MapPin} from 'lucide-react';
export type MapFocus={spotSlug?:string;creatureName?:string};
export function openWorldMap(focus:MapFocus={}){window.dispatchEvent(new CustomEvent('tracker:open-map',{detail:focus}));}
export function MapSpotButton({slug,mapped,label}:{slug:string;mapped?:unknown;label?:string}){return mapped?<button type="button" className="small-button map-open-button" onClick={()=>openWorldMap({spotSlug:slug})}><MapPin size={14}/> {label??"Ver entrada no mapa"}</button>:null;}
