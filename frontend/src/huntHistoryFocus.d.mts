export type HuntHistoryFocus={characterId:number;since:string;until:string;label:string;spotSlug?:string;returnTo?:'dashboard';day?:string};
export function readHuntHistoryFocus(value:unknown,characterId:number|null):HuntHistoryFocus|null;
