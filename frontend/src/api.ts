export type User = { id: string; email: string | null; display_name: string | null; preferred_language: "en" | "fa"; role: string };
export type DeviceSession = { family_id: string; channel: string; created_at: string; expires_at: string; revoked_at: string | null };
export type CalcResult = { tool: string; engine_version?: string; inputs?: Record<string,unknown>; outputs: Record<string,{value:number|string;unit:string}>; formulas:{id:string;description:string}[]; steps:string[]; assumptions:string[]; warnings:string[]; disclaimer:string };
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
async function call<T>(path:string, init:RequestInit={}, auth=true, retry=true):Promise<T>{ const headers=new Headers(init.headers); headers.set("Accept","application/json"); if(init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) headers.set("Content-Type","application/json"); if(auth && accessToken) headers.set("Authorization", "Bearer "+accessToken); let res=await fetch(base+path,{...init,headers,credentials:"include"}); if(res.status===401 && auth && retry && await rotateSession()){const retryHeaders=new Headers(init.headers);retryHeaders.set("Accept","application/json");if(init.body && !(init.body instanceof FormData) && !retryHeaders.has("Content-Type")) retryHeaders.set("Content-Type","application/json");if(accessToken)retryHeaders.set("Authorization","Bearer "+accessToken);res=await fetch(base+path,{...init,headers:retryHeaders,credentials:"include"});} if(!res.ok){const body=await res.json().catch(()=>null) as {error?:{message?:string};detail?:string}|null; throw new Error(body?.error?.message || body?.detail || "Request failed ("+res.status+")");} if(res.status===204)return undefined as T; return res.json() as Promise<T>; }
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
export type AIModelCatalog = {
  enabled: boolean;
  provider: string;
  models: {id:string;vision:boolean;default:boolean;input_price_per_million:string|null;output_price_per_million:string|null}[];
  current_plan: {id:string;monthly_requests:number;monthly_spend_usd:string;requests_per_minute:number;daily_requests:number;daily_tokens:number;daily_spend_usd:string;monthly_tokens:number;max_image_bytes:number;max_output_tokens:number};
  plans: {id:string;monthly_requests:number;monthly_spend_usd:string;requests_per_minute:number;daily_requests:number;daily_tokens:number;daily_spend_usd:string;monthly_tokens:number;max_image_bytes:number;max_output_tokens:number}[];
  usage: {daily_requests:number;daily_tokens:number;daily_spend_usd:string;monthly_requests:number;monthly_tokens:number;monthly_spend_usd:string};
};
export async function getAICatalog(): Promise<AIModelCatalog> {
  return call<AIModelCatalog>("/api/v1/ai/catalog");
}
export async function createAIDesignBrief(input: {
  project_type:string; project_location?:string; site_area_m2?:number;
  users_and_occupants:string; goals:string; known_spaces:string[];
  constraints:string; language:"auto"|"fa"|"en"; model_id?:string;
  consent_to_external_processing:boolean;
}): Promise<Record<string,unknown>> {
  return call("/api/v1/ai/design-brief",{method:"POST",body:JSON.stringify(input)});
}
export async function compareAIDesignDecisions(input: {
  design_question:string; options:string[]; criteria:string[];
  criterion_weights:Record<string,number>; known_evidence:string; unknowns:string[];
  language:"auto"|"fa"|"en"; model_id?:string; consent_to_external_processing:boolean;
}): Promise<Record<string,unknown>> {
  return call("/api/v1/ai/design-decisions",{method:"POST",body:JSON.stringify(input)});
}
export async function analyzeAIImage(file:File,prompt:string,consent:boolean,modelId?:string,language:"auto"|"fa"|"en"="auto"):Promise<Record<string,unknown>> {
  const form=new FormData();
  form.append("image",file); form.append("prompt",prompt);
  form.append("consent_to_external_processing",String(consent));
  form.append("language",language);
  if(modelId)form.append("model_id",modelId);
  return call("/api/v1/ai/images/analyze",{method:"POST",body:form});
}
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
  modelId?: string,
): Promise<AIConversationTurn> {
  return call<AIConversationTurn>("/api/v1/ai/conversations", {
    method: "POST",
    body: JSON.stringify({
      prompt,
      consent_to_external_processing: consentToExternalProcessing,
      save_history: saveHistory,
      ...(modelId ? { model_id: modelId } : {}),
    }),
  });
}
export async function sendAIMessage(
  id: string,
  prompt: string,
  consentToExternalProcessing: boolean,
  modelId?: string,
): Promise<AIConversationTurn> {
  return call<AIConversationTurn>(
    "/api/v1/ai/conversations/" + encodeURIComponent(id) + "/messages",
    {
      method: "POST",
      body: JSON.stringify({
        prompt,
        consent_to_external_processing: consentToExternalProcessing,
        ...(modelId ? { model_id: modelId } : {}),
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

export type ProjectStatus = "active" | "paused" | "completed" | "archived";
export type Project = {
  id: string;
  parent_project_id: string | null;
  name: string;
  description: string | null;
  location: string | null;
  building_type: string | null;
  status: ProjectStatus;
  start_at: string | null;
  due_at: string | null;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
};
export type ProjectNote = {
  id: string; project_id: string; title: string; body: string;
  created_at: string; updated_at: string;
};
export type ProjectTask = {
  id: string; project_id: string; title: string; description: string | null;
  status: "todo" | "in_progress" | "done"; priority: "low" | "normal" | "high";
  start_at: string | null; due_at: string | null;
  estimated_hours: number | null; actual_hours: number | null; completed_at: string | null;
  created_at: string; updated_at: string;
};
export async function listProjects(includeArchived = false): Promise<{items: Project[]; limit: number; offset: number}> {
  return call("/api/v1/projects?include_archived=" + String(includeArchived));
}
export async function createProject(input: {name: string; description?: string; location?: string; building_type?: string; parent_project_id?: string; start_at?: string; due_at?: string}): Promise<Project> {
  return call("/api/v1/projects", {method:"POST", body:JSON.stringify(input)});
}
export async function archiveProject(id: string): Promise<Project> {
  return call("/api/v1/projects/" + encodeURIComponent(id) + "/archive", {method:"POST"});
}
export async function restoreProject(id: string): Promise<Project> {
  return call("/api/v1/projects/" + encodeURIComponent(id) + "/restore", {method:"POST"});
}
export async function listProjectNotes(id: string): Promise<ProjectNote[]> {
  return call("/api/v1/projects/" + encodeURIComponent(id) + "/notes");
}
export async function createProjectNote(id: string, input: {title:string; body:string}): Promise<ProjectNote> {
  return call("/api/v1/projects/" + encodeURIComponent(id) + "/notes", {method:"POST", body:JSON.stringify(input)});
}
export async function listProjectTasks(id: string): Promise<ProjectTask[]> {
  return call("/api/v1/projects/" + encodeURIComponent(id) + "/tasks");
}
export async function createProjectTask(id: string, input: {title:string; priority:"low"|"normal"|"high"; start_at?:string; due_at?:string; estimated_hours?:number}): Promise<ProjectTask> {
  return call("/api/v1/projects/" + encodeURIComponent(id) + "/tasks", {method:"POST", body:JSON.stringify(input)});
}
export async function updateProjectTask(projectId:string, taskId:string, input:{status?:"todo"|"in_progress"|"done";actual_hours?:number|null}): Promise<ProjectTask> {
  return call("/api/v1/projects/" + encodeURIComponent(projectId) + "/tasks/" + encodeURIComponent(taskId), {method:"PATCH", body:JSON.stringify(input)});
}

export async function updateProject(id:string, input: {name?:string; description?:string|null; location?:string|null; building_type?:string|null; status?:"active"|"paused"|"completed"; start_at?:string|null; due_at?:string|null}): Promise<Project> {
  return call("/api/v1/projects/" + encodeURIComponent(id), {method:"PATCH", body:JSON.stringify(input)});
}
export async function deleteProjectNote(projectId:string, noteId:string): Promise<void> {
  await call<void>("/api/v1/projects/" + encodeURIComponent(projectId) + "/notes/" + encodeURIComponent(noteId), {method:"DELETE"});
}
export async function deleteProjectTask(projectId:string, taskId:string): Promise<void> {
  await call<void>("/api/v1/projects/" + encodeURIComponent(projectId) + "/tasks/" + encodeURIComponent(taskId), {method:"DELETE"});
}

export type StoredFile = {id:string;project_id:string|null;document_group_id:string|null;version_number:number;original_name:string;content_type:string;size_bytes:number;sha256:string;extraction_status:string;page_count:number|null;created_at:string};
export async function listFiles(projectId?:string):Promise<StoredFile[]>{return call<StoredFile[]>("/api/v1/files"+(projectId?"?project_id="+encodeURIComponent(projectId):""));}
export async function uploadFile(file:File,projectId?:string):Promise<StoredFile>{const form=new FormData();form.append("upload",file);if(projectId)form.append("project_id",projectId);return call<StoredFile>("/api/v1/files",{method:"POST",body:form});}
export async function deleteFile(id:string):Promise<void>{return call<void>("/api/v1/files/"+encodeURIComponent(id),{method:"DELETE"});}
export async function downloadFile(id:string):Promise<Blob>{const headers=new Headers();if(accessToken)headers.set("Authorization","Bearer "+accessToken);let response=await fetch(base+"/api/v1/files/"+encodeURIComponent(id)+"/download",{headers,credentials:"include"});if(response.status===401&&await rotateSession()){const retryHeaders=new Headers();if(accessToken)retryHeaders.set("Authorization","Bearer "+accessToken);response=await fetch(base+"/api/v1/files/"+encodeURIComponent(id)+"/download",{headers:retryHeaders,credentials:"include"});}if(!response.ok)throw new Error("File download failed ("+response.status+")");return response.blob();}


export type CalculationHistoryItem = {
  id: string;
  tool: string;
  title: string;
  engine_version: string;
  project_id: string | null;
  created_at: string;
};
export type CalculationHistoryDetail = CalculationHistoryItem & {
  inputs: Record<string, unknown>;
  result: CalcResult;
};
export async function saveCalculation(
  tool: string,
  inputs: Record<string, unknown>,
  title?: string,
  projectId?: string,
): Promise<CalculationHistoryDetail> {
  return call<CalculationHistoryDetail>("/api/v1/calculations/history", {
    method: "POST",
    body: JSON.stringify({
      tool,
      inputs,
      ...(title ? { title } : {}),
      ...(projectId ? { project_id: projectId } : {}),
    }),
  });
}
export async function listCalculationHistory(
  limit = 20,
  offset = 0,
): Promise<{ items: CalculationHistoryItem[]; limit: number; offset: number }> {
  return call("/api/v1/calculations/history?limit=" + limit + "&offset=" + offset);
}
export async function getCalculationHistory(id: string): Promise<CalculationHistoryDetail> {
  return call<CalculationHistoryDetail>("/api/v1/calculations/history/" + encodeURIComponent(id));
}
export async function deleteCalculationHistory(id: string): Promise<void> {
  await call<void>("/api/v1/calculations/history/" + encodeURIComponent(id), { method: "DELETE" });
}

export type ProjectDashboard = {
  total_projects:number; active_projects:number; paused_projects:number;
  completed_projects:number; archived_projects:number; total_tasks:number;
  todo_tasks:number; in_progress_tasks:number; done_tasks:number;
  overdue_tasks:number; completion_percent:number; upcoming_tasks:ProjectTask[];
};
export type ProjectReport = {
  project:Project; total_tasks:number; todo_tasks:number; in_progress_tasks:number;
  done_tasks:number; overdue_tasks:number; completion_percent:number;
  estimated_hours:number; actual_hours:number; documents_count:number;
  notes_count:number; generated_at:string;
};
export type ProjectActivity = {
  id:string; event_type:string; project_id:string; occurred_at:string;
};
export type ProjectDocument = {
  id:string; name:string; content_type:string; size_bytes:number; created_at:string;
};
export async function getProjectDashboard():Promise<ProjectDashboard>{
  return call<ProjectDashboard>("/api/v1/projects/overview/dashboard");
}
export async function listSubprojects(id:string):Promise<Project[]>{
  return call<Project[]>("/api/v1/projects/"+encodeURIComponent(id)+"/subprojects");
}
export async function getProjectReport(id:string):Promise<ProjectReport>{
  return call<ProjectReport>("/api/v1/projects/"+encodeURIComponent(id)+"/report");
}
export async function listProjectActivity(id:string):Promise<ProjectActivity[]>{
  return call<ProjectActivity[]>("/api/v1/projects/"+encodeURIComponent(id)+"/activity");
}
export async function listProjectDocuments(id:string):Promise<ProjectDocument[]>{
  return call<ProjectDocument[]>("/api/v1/projects/"+encodeURIComponent(id)+"/documents");
}

export type FileExtraction = { file_id:string; status:string; text:string; page_count:number|null; metadata:Record<string,unknown> };
export type DrawingAnalysis = { file_id:string; analysis:{ drawing_types:string[]; scale:string|null; dimension_candidates:{first:string;first_unit:string;second:string;second_unit:string}[]; room_labels:string[]; page_count:number|null; text_characters:number; limitations:string[] } };
export async function searchFiles(query:string):Promise<StoredFile[]> {
  return call<StoredFile[]>("/api/v1/files/search?q="+encodeURIComponent(query));
}
export async function extractFile(id:string,runOcr=true):Promise<FileExtraction> {
  return call<FileExtraction>("/api/v1/files/"+encodeURIComponent(id)+"/extract?run_ocr="+String(runOcr),{method:"POST"});
}
export async function analyzeDrawing(id:string):Promise<DrawingAnalysis> {
  return call<DrawingAnalysis>("/api/v1/files/"+encodeURIComponent(id)+"/analyze-drawing",{method:"POST"});
}
export async function listFileVersions(id:string):Promise<StoredFile[]> {
  return call<StoredFile[]>("/api/v1/files/"+encodeURIComponent(id)+"/versions");
}
export async function uploadFileVersion(id:string,file:File):Promise<StoredFile> {
  const form=new FormData();form.append("upload",file);
  return call<StoredFile>("/api/v1/files/"+encodeURIComponent(id)+"/versions",{method:"POST",body:form});
}
export async function restoreFileVersion(id:string,versionId:string):Promise<StoredFile> {
  return call<StoredFile>("/api/v1/files/"+encodeURIComponent(id)+"/versions/"+encodeURIComponent(versionId)+"/restore",{method:"POST"});
}
async function privateFileBlob(path:string):Promise<Blob> {
  const headers=new Headers();if(accessToken)headers.set("Authorization","Bearer "+accessToken);
  let response=await fetch(base+path,{headers,credentials:"include"});
  if(response.status===401&&await rotateSession()){
    const retryHeaders=new Headers();if(accessToken)retryHeaders.set("Authorization","Bearer "+accessToken);
    response=await fetch(base+path,{headers:retryHeaders,credentials:"include"});
  }
  if(!response.ok)throw new Error("File preview failed ("+response.status+")");
  return response.blob();
}
export async function previewFile(id:string):Promise<Blob> {
  return privateFileBlob("/api/v1/files/"+encodeURIComponent(id)+"/preview");
}


export type SubscriptionPlan = {
  id: "free" | "student" | "professional" | "studio";
  description: string;
  monthly_price: string | null;
  currency: string | null;
  billing_available: boolean;
  limits: Record<string, number | string>;
};
export type SubscriptionState = {
  plan: string;
  status: string;
  provider: string;
  current_period_start: string | null;
  current_period_end: string | null;
  cancel_at_period_end: boolean;
  can_manage: boolean;
};
export async function getSubscriptionPlans(): Promise<{plans:SubscriptionPlan[];billing_status:string;message:string}> {
  return call("/api/v1/subscription/plans");
}
export async function getMySubscription(): Promise<{subscription:SubscriptionState;plan:SubscriptionPlan;billing_mode:string}> {
  return call("/api/v1/subscription/me");
}
export async function startSubscriptionCheckout(plan:"student"|"professional"|"studio"): Promise<{subscription:SubscriptionState;simulation:boolean;notice:string}> {
  return call("/api/v1/subscription/checkout",{method:"POST",body:JSON.stringify({plan})});
}
export async function cancelMySubscription(): Promise<{subscription:SubscriptionState;notice:string}> {
  return call("/api/v1/subscription/cancel",{method:"POST",body:JSON.stringify({confirm:true})});
}
