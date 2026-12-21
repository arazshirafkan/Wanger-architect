import type { } from "react";
export type User = { id: string; email: string | null; display_name: string | null; preferred_language: "en" | "fa"; role: string };
export type DeviceSession = { family_id: string; channel: string; created_at: string; expires_at: string; revoked_at: string | null };
export type CalcResult = { tool: string; outputs: Record<string,{value:number|string;unit:string}>; formulas:{id:string;description:string}[]; steps:string[]; assumptions:string[]; warnings:string[]; disclaimer:string };
const base=(import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/,"");
let accessToken: string | null = null;
let miniRefresh: string | null = null;
function csrf(): string { const m=document.cookie.match(/(?:^|; )wanger_csrf=([^;]*)/); return m ? decodeURIComponent(m[1]) : ""; }
async function call<T>(path:string, init:RequestInit={}, auth=true):Promise<T>{ const headers=new Headers(init.headers); headers.set("Accept","application/json"); if(init.body && !headers.has("Content-Type")) headers.set("Content-Type","application/json"); if(auth && accessToken) headers.set("Authorization", "Bearer "+accessToken); const res=await fetch(base+path,{...init,headers,credentials:"include"}); if(!res.ok){const body=await res.json().catch(()=>null) as {error?:{message?:string};detail?:string}|null; throw new Error(body?.error?.message || body?.detail || "Request failed ("+res.status+")");} if(res.status===204)return undefined as T; return res.json() as Promise<T>; }
export async function challenge():Promise<string>{return (await call<{nonce:string}>("/api/v1/auth/google/challenge",{method:"POST"},false)).nonce;}
export async function login(idToken:string,nonce:string,initData?:string):Promise<User>{const r=await call<{access_token:string;refresh_token:string|null;user:User}>("/api/v1/auth/google",{method:"POST",body:JSON.stringify({id_token:idToken,nonce,channel:initData?"telegram_mini_app":"browser",...(initData?{init_data:initData}:{})})},false);accessToken=r.access_token;miniRefresh=r.refresh_token;return r.user;}
export async function restore():Promise<User|null>{try{const c=csrf();const r=await call<{access_token:string;refresh_token:string|null;user:User}>("/api/v1/auth/refresh",{method:"POST",headers:c?{"X-CSRF-Token":c}:{},...(miniRefresh?{body:JSON.stringify({refresh_token:miniRefresh})}:{})},false);accessToken=r.access_token;if(r.refresh_token)miniRefresh=r.refresh_token;return r.user;}catch{return null;}}
export async function logout():Promise<void>{try{await call<void>("/api/v1/auth/logout",{method:"POST"});}finally{accessToken=null;miniRefresh=null;}}
export async function sessions():Promise<DeviceSession[]>{return (await call<{sessions:DeviceSession[]}>("/api/v1/auth/sessions")).sessions;}
export async function revoke(id:string):Promise<void>{await call<void>("/api/v1/auth/sessions/"+encodeURIComponent(id),{method:"DELETE"});}
export async function revokeAll():Promise<void>{await call<void>("/api/v1/auth/sessions",{method:"DELETE"});accessToken=null;miniRefresh=null;}
export async function setLanguage(language:"en"|"fa"):Promise<User>{return call<User>("/api/v1/auth/preferences",{method:"PATCH",body:JSON.stringify({preferred_language:language})});}
export async function runCalc(tool:string,inputs:Record<string,unknown>):Promise<CalcResult>{return call<CalcResult>("/api/v1/calculations/"+encodeURIComponent(tool),{method:"POST",body:JSON.stringify({inputs})});}
export function isTelegram():boolean{return Boolean(window.Telegram?.WebApp?.initData);}
export function initData():string{return window.Telegram?.WebApp?.initData || "";}
export function readyTelegram():void{window.Telegram?.WebApp?.ready();window.Telegram?.WebApp?.expand();}
declare global { interface ImportMeta { env:{VITE_API_BASE_URL?:string;VITE_GOOGLE_CLIENT_ID?:string}; } interface Window { google?:{accounts:{id:{initialize:(c:{client_id:string;nonce:string;callback:(r:{credential:string})=>void})=>void;prompt:()=>void;}}}; Telegram?:{WebApp?:{initData:string;ready:()=>void;expand:()=>void}}; } }