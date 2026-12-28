export type WorkspaceRoute={page:string;questSlug?:string;profileId?:number};
export const workspacePages:string[];
export function parseWorkspaceRoute(hash:string):WorkspaceRoute|null;
export function workspaceHash(route:WorkspaceRoute):string;
export function setWorkspaceRoute(route:WorkspaceRoute,options?:{replace?:boolean}):void;
