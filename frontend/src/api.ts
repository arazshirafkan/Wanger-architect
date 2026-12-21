export type User = { id: string; email: string | null; display_name: string | null; preferred_language: "en" | "fa"; role: string };
export type DeviceSession = { family_id: string; channel: string; created_at: string; expires_at: string; revoked_at: string | null };
export type CalcResult = { tool: string; outputs: Record<string,{value:number|string;unit:string}>; formulas:{id:string;description:string}[]; steps:string[]; assumptions:string[]; warnings:string[]; disclaimer:string };
const base=(import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/,"");
let accessToken: string | null = null;
let miniRefresh: string | null = null;
let refreshInFlight: Promise<{user:User}|null> | null = null;
async function performRotateSession():Promise<{user:User}|null>{if(isTelegram()&&!miniRefresh)return null;try{let headers:Record<string,string>={};let body:string|undefined;if(miniRefresh){body=JSON.stringify({refresh_token:miniRefresh});headers["Content-Type"]="application/json";}else{const csrfResponse=await fetch(base+"/api/v1/auth/csrf",{credentials:"include"});if(!csrfResponse.ok)return null;const proof=await csrfResponse.json() as {csrf_token:string};headers["X-CSRF-Token"]=proof.csrf_token;}const response=await fetch(base+"/api/v1/auth/refresh",{method:"POST",headers,body,credentials:"include"});if(!response.ok)return null;const result=await response.json() as {access_token:string;refresh_token:string|null;user:User};accessToken=result.access_token;if(result.refresh_token)miniRefresh=result.refresh_token;return {user:result.user};}catch{return null;}}
function rotateSession():Promise<{user:User}|null>{
  // A refresh token is single-use. All concurrent 401 responses must share
  // one rotation request, otherwise a second request can look like token
  // replay and revoke the entire session family.
  if(!refreshInFlight){
    refreshInFlight=performRotateSession().finally(()=>{refreshInFlight=null;});
  }
  return refreshInFlight;
}
async function call<T>(path:string, init:RequestInit={}, auth=true, retry=true):Promise<T>{ const headers=new Headers(init.headers); headers.set("Accept","application/json"); if(init.body && !headers.has("Content-Type")) headers.set("Content-Type","application/json"); if(auth && accessToken) headers.set("Authorization", "Bearer "+accessToken); let res=await fetch(base+path,{...init,headers,credentials:"include"}); if(res.status===401 && auth && retry && await rotateSession()){const retryHeaders=new Headers(init.headers);retryHeaders.set("Accept","application/json");if(init.body&&!retryHeaders.has("Content-Type"))retryHeaders.set("Content-Type","application/json");if(accessToken)retryHeaders.set("Authorization","Bearer "+accessToken);res=await fetch(base+path,{...init,headers:retryHeaders,credentials:"include"});} if(!res.ok){const body=await res.json().catch(()=>null) as {error?:{message?:string};detail?:string}|null; throw new Error(body?.error?.message || body?.detail || "Request failed ("+res.status+")");} if(res.status===204)return undefined as T; return res.json() as Promise<T>; }
export async function challenge():Promise<string>{return (await call<{nonce:string}>("/api/v1/auth/google/challenge",{method:"POST"},false)).nonce;}
export async function login(idToken:string,nonce:string,initData?:string):Promise<User>{const r=await call<{access_token:string;refresh_token:string|null;user:User}>("/api/v1/auth/google",{method:"POST",body:JSON.stringify({id_token:idToken,nonce,channel:initData?"telegram_mini_app":"browser",...(initData?{init_data:initData}:{})})},false);accessToken=r.access_token;miniRefresh=r.refresh_token;return r.user;}
export async function restore():Promise<User|null>{const result=await rotateSession();return result?.user??null;}
export async function logout():Promise<void>{try{await call<void>("/api/v1/auth/logout",{method:"POST"});}finally{accessToken=null;miniRefresh=null;}}
export async function sessions():Promise<DeviceSession[]>{return (await call<{sessions:DeviceSession[]}>("/api/v1/auth/sessions")).sessions;}
export async function revoke(id:string):Promise<void>{await call<void>("/api/v1/auth/sessions/"+encodeURIComponent(id),{method:"DELETE"});}
export async function revokeAll():Promise<void>{await call<void>("/api/v1/auth/sessions",{method:"DELETE"});accessToken=null;miniRefresh=null;}
export async function setLanguage(language:"en"|"fa"):Promise<User>{return call<User>("/api/v1/auth/preferences",{method:"PATCH",body:JSON.stringify({preferred_language:language})});}
export async function runCalc(tool:string,inputs:Record<string,unknown>):Promise<CalcResult>{return call<CalcResult>("/api/v1/calculations/"+encodeURIComponent(tool),{method:"POST",body:JSON.stringify({inputs})});}
export function isTelegram():boolean{return Boolean(window.Telegram?.WebApp)||/Telegram/i.test(navigator.userAgent);}
export function initData():string{return window.Telegram?.WebApp?.initData || "";}
export function readyTelegram():void{window.Telegram?.WebApp?.ready();window.Telegram?.WebApp?.expand();}
declare global { interface ImportMeta { env:{VITE_API_BASE_URL?:string;VITE_GOOGLE_CLIENT_ID?:string}; } interface Window { google?:{accounts:{id:{initialize:(c:{client_id:string;nonce:string;callback:(r:{credential:string})=>void})=>void;renderButton:(element:HTMLElement,options:Record<string,string|number>)=>void;}}}; Telegram?:{WebApp?:{initData:string;ready:()=>void;expand:()=>void}}; } }

export type AIConversationSummary = {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  expires_at: string;
};
export type AIStoredMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  provider: string | null;
  model: string | null;
  created_at: string;
};
export type AIConversationDetail = AIConversationSummary & { messages: AIStoredMessage[] };
export type AIConversationList = { items: AIConversationSummary[]; retention_days: number };
export type AIConversationTurn = {
  conversation_id: string;
  title: string;
  user_message: AIStoredMessage;
  assistant_message: AIStoredMessage;
  usage: { input_tokens: number | null; output_tokens: number | null; estimated_cost_usd: number | null };
  disclaimer: string;
  expires_at: string;
};
export async function listAIConversations(): Promise<AIConversationList> {
  return call<AIConversationList>("/api/v1/ai/conversations");
}
export async function getAIConversation(id: string): Promise<AIConversationDetail> {
  return call<AIConversationDetail>("/api/v1/ai/conversations/" + encodeURIComponent(id));
}
export async function createAIConversation(
  prompt: string,
  consentToExternalProcessing: boolean,
  saveHistory: boolean,
): Promise<AIConversationTurn> {
  return call<AIConversationTurn>("/api/v1/ai/conversations", {
    method: "POST",
    body: JSON.stringify({
      prompt,
      consent_to_external_processing: consentToExternalProcessing,
      save_history: saveHistory,
    }),
  });
}
export async function sendAIMessage(
  id: string,
  prompt: string,
  consentToExternalProcessing: boolean,
): Promise<AIConversationTurn> {
  return call<AIConversationTurn>(
    "/api/v1/ai/conversations/" + encodeURIComponent(id) + "/messages",
    {
      method: "POST",
      body: JSON.stringify({
        prompt,
        consent_to_external_processing: consentToExternalProcessing,
      }),
    },
  );
}
export async function deleteAIConversation(id: string): Promise<void> {
  await call<void>("/api/v1/ai/conversations/" + encodeURIComponent(id), { method: "DELETE" });
}
export async function deleteAllAIConversations(): Promise<void> {
  await call<void>("/api/v1/ai/conversations", { method: "DELETE" });
}
