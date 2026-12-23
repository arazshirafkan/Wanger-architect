import { useEffect, useState } from "react";
import {
  getProjectDashboard, listProjects, listFiles, listCalculationHistory,
  type ProjectDashboard, type Project, type StoredFile, type CalculationHistoryItem, type User,
} from "./api";

type Lang = "en" | "fa";
type Destination = "calculators" | "projects" | "documents" | "history" | "ai" | "account";
const copy = {
  en: {
    eyebrow:"YOUR WANGER WORKSPACE", welcome:"Welcome back", subtitle:"A clear view of your projects, design tools and recent work.",
    projects:"Projects", active:"Active", tasks:"Tasks", completed:"Completed", progress:"Overall progress", overdue:"Overdue tasks",
    quick:"Quick actions", newProject:"Create a project", calculate:"Open calculators", documents:"Manage documents", assistant:"AI Architect",
    gettingStarted:"Get started", gettingStartedText:"A short path to setting up your architecture workspace.", stepProject:"Create your first project",
    stepCalculate:"Run an architectural calculation", stepDocuments:"Upload a project document", stepExplore:"Explore AI Architect",
    markDone:"Mark complete", reopen:"Show getting started", upcoming:"Upcoming work", recentProjects:"Recent projects",
    recentFiles:"Recent documents", recentCalculations:"Recent calculations", noProjects:"Your projects will appear here when you create one.",
    noTasks:"No upcoming tasks. Add tasks to a project to see their deadlines here.",
    noFiles:"No documents uploaded yet.", noCalculations:"Saved calculations will appear here.",
    viewProjects:"View projects", viewDocuments:"View documents", viewHistory:"View history", due:"Due",
    unavailable:"Some workspace summaries could not be loaded. Open the relevant section to retry.",
    loading:"Loading your workspace…", done:"Completed", paused:"Paused", remaining:"to go",
  },
  fa: {
    eyebrow:"فضای کاری وانگر", welcome:"خوش برگشتی", subtitle:"نمایی روشن از پروژه‌ها، ابزارهای طراحی و فعالیت‌های اخیرت.",
    projects:"پروژه‌ها", active:"فعال", tasks:"وظایف", completed:"تکمیل‌شده", progress:"پیشرفت کلی", overdue:"وظایف عقب‌افتاده",
    quick:"دسترسی سریع", newProject:"ایجاد پروژه", calculate:"بازکردن محاسبات", documents:"مدیریت اسناد", assistant:"معمار هوشمند",
    gettingStarted:"شروع سریع", gettingStartedText:"چند قدم کوتاه برای راه‌اندازی فضای کاری معماری.", stepProject:"اولین پروژه‌ات را بساز",
    stepCalculate:"یک محاسبه معماری انجام بده", stepDocuments:"یک سند پروژه بارگذاری کن", stepExplore:"معمار هوشمند را بررسی کن",
    markDone:"تکمیل شد", reopen:"نمایش راهنمای شروع", upcoming:"کارهای پیش‌رو", recentProjects:"پروژه‌های اخیر",
    recentFiles:"اسناد اخیر", recentCalculations:"محاسبات اخیر", noProjects:"پروژه‌های ایجادشده در این بخش نمایش داده می‌شوند.",
    noTasks:"وظیفه نزدیک به موعدی وجود ندارد. برای نمایش موعدها به پروژه وظیفه اضافه کن.",
    noFiles:"هنوز سندی بارگذاری نشده است.", noCalculations:"محاسبات ذخیره‌شده در این بخش نمایش داده می‌شوند.",
    viewProjects:"مشاهده پروژه‌ها", viewDocuments:"مشاهده اسناد", viewHistory:"تاریخچه محاسبات", due:"موعد",
    unavailable:"بارگذاری بخشی از خلاصه فضای کار ناموفق بود. برای تلاش دوباره وارد همان بخش شو.",
    loading:"در حال بارگذاری فضای کار…", done:"انجام‌شده", paused:"متوقف", remaining:"باقی‌مانده",
  },
};
const steps: {id:string;destination:Destination;labelKey:"stepProject"|"stepCalculate"|"stepDocuments"|"stepExplore"}[] = [
  {id:"project",destination:"projects",labelKey:"stepProject"},
  {id:"calculator",destination:"calculators",labelKey:"stepCalculate"},
  {id:"document",destination:"documents",labelKey:"stepDocuments"},
  {id:"ai",destination:"ai",labelKey:"stepExplore"},
];
const storageKey="wanger-architect:onboarding:v1";

export default function Dashboard({lang,user,onNavigate}:{lang:Lang;user:User;onNavigate:(page:Destination)=>void}) {
  const t=copy[lang];
  const [summary,setSummary]=useState<ProjectDashboard|null>(null);
  const [projects,setProjects]=useState<Project[]>([]);
  const [files,setFiles]=useState<StoredFile[]>([]);
  const [history,setHistory]=useState<CalculationHistoryItem[]>([]);
  const [loaded,setLoaded]=useState(false);
  const [partial,setPartial]=useState(false);
  const [completedSteps,setCompletedSteps]=useState<string[]>([]);
  const [onboardingVisible,setOnboardingVisible]=useState(true);

  useEffect(()=>{
    try {
      const saved=JSON.parse(localStorage.getItem(storageKey)??"{}") as {completed?:string[];hidden?:boolean};
      setCompletedSteps(Array.isArray(saved.completed)?saved.completed.filter(x=>steps.some(s=>s.id===x)):[]);
      setOnboardingVisible(!saved.hidden);
    } catch { setCompletedSteps([]); }
  },[]);

  useEffect(()=>{
    let active=true;
    async function load(){
      const results=await Promise.allSettled([getProjectDashboard(),listProjects(),listFiles(),listCalculationHistory(5,0)]);
      if(!active)return;
      const [dashboardResult,projectResult,fileResult,historyResult]=results;
      if(dashboardResult.status==="fulfilled")setSummary(dashboardResult.value);
      if(projectResult.status==="fulfilled")setProjects(projectResult.value.items.slice(0,4));
      if(fileResult.status==="fulfilled")setFiles(fileResult.value.slice(0,4));
      if(historyResult.status==="fulfilled")setHistory(historyResult.value.items.slice(0,4));
      setPartial(results.some(x=>x.status==="rejected"));
      setLoaded(true);
    }
    void load();
    return ()=>{active=false;};
  },[]);

  function persist(next:string[],hidden= !onboardingVisible){
    setCompletedSteps(next);
    try{localStorage.setItem(storageKey,JSON.stringify({completed:next,hidden}));}catch{/* storage can be disabled */}
  }
  function toggleStep(id:string){
    const next=completedSteps.includes(id)?completedSteps.filter(x=>x!==id):[...completedSteps,id];
    persist(next);
    if(next.length===steps.length){setOnboardingVisible(false);try{localStorage.setItem(storageKey,JSON.stringify({completed:next,hidden:true}));}catch{/* storage can be disabled */}}
  }
  function hideOnboarding(){
    setOnboardingVisible(false);
    try{localStorage.setItem(storageKey,JSON.stringify({completed:completedSteps,hidden:true}));}catch{/* storage can be disabled */}
  }
  const number=(value:number|undefined)=>value===undefined?"—":value.toLocaleString(lang==="fa"?"fa-IR":"en-US");
  const percent=(value:number|undefined)=>value===undefined?"—":Math.max(0,Math.min(100,value))+"%";
  const name=user.display_name?.trim().split(/\s+/)[0]||(lang==="fa"?"معمار":"Architect");

  return <div className="content dashboard-page">
    <section className="dashboard-hero">
      <div className="dashboard-hero-copy">
        <small>{t.eyebrow}</small>
        <h1>{t.welcome}, {name}.</h1>
        <p>{t.subtitle}</p>
        <div className="dashboard-hero-actions">
          <button className="primary compact" onClick={()=>onNavigate("projects")}>{t.newProject}<span aria-hidden="true">↗</span></button>
          <button className="secondary compact" onClick={()=>onNavigate("calculators")}>{t.calculate}</button>
        </div>
      </div>
      <div className="dashboard-hero-mark" aria-hidden="true"><span>W</span><i/><b/></div>
    </section>

    <section className="dashboard-metrics" aria-label={lang==="fa"?"خلاصه عملکرد":"Workspace overview"}>
      <article className="dashboard-metric"><span>{t.projects}</span><b>{number(summary?.total_projects)}</b><small>{number(summary?.active_projects)} {t.active}</small></article>
      <article className="dashboard-metric"><span>{t.tasks}</span><b>{number(summary?.total_tasks)}</b><small>{number(summary?.done_tasks)} {t.completed}</small></article>
      <article className="dashboard-metric"><span>{t.progress}</span><b>{percent(summary?.completion_percent)}</b><div className="dashboard-progress" role="progressbar" aria-label={t.progress} aria-valuemin={0} aria-valuemax={100} aria-valuenow={summary?Math.max(0,Math.min(100,summary.completion_percent)):0}><i style={{width:percent(summary?.completion_percent)}}/></div></article>
      <article className="dashboard-metric attention"><span>{t.overdue}</span><b>{number(summary?.overdue_tasks)}</b><small>{lang==="fa"?"نیازمند پیگیری":"Needs attention"}</small></article>
    </section>

    {onboardingVisible?<section className="onboarding-panel" aria-labelledby="onboarding-title">
      <div className="onboarding-heading"><div><small>WANGER / FIRST STEPS</small><h2 id="onboarding-title">{t.gettingStarted}</h2><p>{t.gettingStartedText}</p></div><button className="link" onClick={hideOnboarding} aria-label={lang==="fa"?"بستن راهنمای شروع":"Dismiss getting started"}>×</button></div>
      <div className="onboarding-steps">
        {steps.map((step,index)=><article className={completedSteps.includes(step.id)?"onboarding-step complete":"onboarding-step"} key={step.id}>
          <label><input type="checkbox" checked={completedSteps.includes(step.id)} onChange={()=>toggleStep(step.id)}/><span className="step-number">{completedSteps.includes(step.id)?"✓":index+1}</span><span>{t[step.labelKey]}</span></label>
          <button className="link" onClick={()=>onNavigate(step.destination)}>{lang==="fa"?"رفتن":"Open"} ↗</button>
        </article>)}
      </div>
      <div className="onboarding-footer"><span>{completedSteps.length} / {steps.length} {t.done}</span><div className="onboarding-progress"><i style={{width:(completedSteps.length/steps.length*100)+"%"}}/></div></div>
    </section>:<button className="onboarding-reopen" onClick={()=>{setOnboardingVisible(true);try{localStorage.setItem(storageKey,JSON.stringify({completed:completedSteps,hidden:false}));}catch{/* storage can be disabled */}}}>{t.reopen}</button>}

    <div className="dashboard-section-heading"><div><small>WANGER / OVERVIEW</small><h2>{t.quick}</h2></div></div>
    <section className="dashboard-quick-actions" aria-label={t.quick}>
      <button onClick={()=>onNavigate("projects")}><span className="quick-icon" aria-hidden="true">▦</span><b>{t.newProject}</b><small>{lang==="fa"?"مدیریت برنامه و وظایف":"Plan work and deadlines"}</small><i aria-hidden="true">↗</i></button>
      <button onClick={()=>onNavigate("calculators")}><span className="quick-icon" aria-hidden="true">∑</span><b>{t.calculate}</b><small>{lang==="fa"?"۱۷ ابزار محاسباتی":"17 engineering tools"}</small><i aria-hidden="true">↗</i></button>
      <button onClick={()=>onNavigate("documents")}><span className="quick-icon" aria-hidden="true">▤</span><b>{t.documents}</b><small>{lang==="fa"?"فایل‌ها، OCR و نسخه‌ها":"Files, OCR and versions"}</small><i aria-hidden="true">↗</i></button>
      <button aria-label={lang==="fa"?"رفتن به دستیار طراحی":"Open design assistant"} onClick={()=>onNavigate("ai")}><span className="quick-icon" aria-hidden="true">✳</span><b>{t.assistant}</b><small>{lang==="fa"?"گفت‌وگوی معماری با کنترل هزینه":"Architecture with usage controls"}</small><i aria-hidden="true">↗</i></button>
    </section>

    <div className="dashboard-data-grid">
      <section className="dashboard-data-card">
        <div className="dashboard-card-heading"><h2>{t.upcoming}</h2><button className="link" aria-label={lang==="fa"?"باز کردن فهرست پروژه":"Open project list"} onClick={()=>onNavigate("projects")}>{t.viewProjects} ↗</button></div>
        {summary?.upcoming_tasks?.length?<div className="dashboard-list">{summary.upcoming_tasks.slice(0,5).map(task=><article key={task.id}><span className="task-dot" aria-hidden="true"/><div><b>{task.title}</b><small>{task.priority.replace("_"," ")}</small></div><time>{task.due_at?new Date(task.due_at).toLocaleDateString(lang==="fa"?"fa-IR":"en-GB"): "—"}</time></article>)}</div>:<p className="dashboard-empty">{loaded?t.noTasks:t.loading}</p>}
      </section>
      <section className="dashboard-data-card">
        <div className="dashboard-card-heading"><h2>{t.recentProjects}</h2><button className="link" aria-label={lang==="fa"?"باز کردن فهرست پروژه":"Open project list"} onClick={()=>onNavigate("projects")}>{t.viewProjects} ↗</button></div>
        {projects.length?<div className="dashboard-list">{projects.map(project=><article key={project.id}><span className="project-dot" aria-hidden="true"/><div><b>{project.name}</b><small>{project.location||project.building_type||project.status}</small></div><span className="status-pill">{project.status}</span></article>)}</div>:<p className="dashboard-empty">{loaded?t.noProjects:t.loading}</p>}
      </section>
      <section className="dashboard-data-card">
        <div className="dashboard-card-heading"><h2>{t.recentFiles}</h2><button className="link" onClick={()=>onNavigate("documents")}>{t.viewDocuments} ↗</button></div>
        {files.length?<div className="dashboard-list">{files.map(file=><article key={file.id}><span className="file-dot" aria-hidden="true">▤</span><div><b>{file.original_name}</b><small>{Math.ceil(file.size_bytes/1024).toLocaleString(lang==="fa"?"fa-IR":"en-US")} KB</small></div><span className="status-pill">{file.content_type.split("/").pop()?.toUpperCase()}</span></article>)}</div>:<p className="dashboard-empty">{loaded?t.noFiles:t.loading}</p>}
      </section>
      <section className="dashboard-data-card">
        <div className="dashboard-card-heading"><h2>{t.recentCalculations}</h2><button className="link" onClick={()=>onNavigate("history")}>{t.viewHistory} ↗</button></div>
        {history.length?<div className="dashboard-list">{history.map(item=><article key={item.id}><span className="calc-dot" aria-hidden="true">∑</span><div><b>{item.title}</b><small>{item.tool}</small></div><time>{new Date(item.created_at).toLocaleDateString(lang==="fa"?"fa-IR":"en-GB")}</time></article>)}</div>:<p className="dashboard-empty">{loaded?t.noCalculations:t.loading}</p>}
      </section>
    </div>
    {partial&&<p className="dashboard-partial" role="status">{t.unavailable}</p>}
  </div>;
}
