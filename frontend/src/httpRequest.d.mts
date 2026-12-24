export class ApiError extends Error {status:number;constructor(message:string,status?:number)}
export function requestJson<T>(url:string,options?:RequestInit,config?:{fetcher?:typeof fetch;timeoutMs?:number;retryDelayMs?:number}):Promise<T>;
