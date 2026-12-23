import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  analyzeDrawing, deleteFile, downloadFile, extractFile, listFileVersions, listFiles,
  listProjects, previewFile, restoreFileVersion, searchFiles, uploadFile, uploadFileVersion,
  type DrawingAnalysis, type StoredFile, type Project,
} from "./api";

type Lang = "en" | "fa";
const copy = {
  en: {
    title:"Documents & files",intro:"A private document center for project files, searchable text and drawing review.",
    upload:"Upload PDF or image",project:"Project association",all:"All files",empty:"No files uploaded yet.",
    download:"Download",remove:"Delete",preview:"Preview",extract:"Extract text / OCR",analyze:"Analyze drawing",
    versions:"Versions",restore:"Restore as latest",search:"Search file names and extracted text",
    searchButton:"Search",clear:"Clear search",limit:"PDF, JPEG, PNG or WebP · maximum 20 MiB per file",
    error:"File operation failed.",confirm:"Delete this file permanently?",busy:"Uploading…",
    versionUpload:"Upload a new version",noVersions:"No version history yet.",close:"Close preview",
    text:"Extracted text",analysis:"Drawing analysis",status:"Text status",pageCount:"Pages",
    ocrUnavailable:"OCR engine unavailable in this environment.",restoreConfirm:"Create a new latest version from this version?",
  },
  fa: {
    title:"مرکز اسناد و فایل‌ها",intro:"مرکز خصوصی اسناد پروژه با جست‌وجوی متن استخراج‌شده و بررسی اولیه نقشه‌ها.",
    upload:"بارگذاری PDF یا تصویر",project:"اتصال به پروژه",all:"همه فایل‌ها",empty:"هنوز فایلی بارگذاری نشده است.",
    download:"دریافت",remove:"حذف",preview:"پیش‌نمایش",extract:"استخراج متن / OCR",analyze:"تحلیل نقشه",
    versions:"نسخه‌ها",restore:"بازیابی به‌عنوان نسخه جدید",search:"جست‌وجو در نام فایل و متن استخراج‌شده",
    searchButton:"جست‌وجو",clear:"پاک‌کردن جست‌وجو",limit:"PDF، JPEG، PNG یا WebP · حداکثر ۲۰ مگابایت برای هر فایل",
    error:"عملیات فایل ناموفق بود.",confirm:"این فایل برای همیشه حذف شود؟",busy:"در حال بارگذاری…",
    versionUpload:"بارگذاری نسخه جدید",noVersions:"تاریخچه نسخه‌ای وجود ندارد.",close:"بستن پیش‌نمایش",
    text:"متن استخراج‌شده",analysis:"تحلیل نقشه",status:"وضعیت استخراج",pageCount:"تعداد صفحات",
    ocrUnavailable:"موتور OCR در این محیط در دسترس نیست.",restoreConfirm:"از این نسخه، یک نسخه جدید و جاری ساخته شود؟",
  },
};

export default function Documents({ lang }: { lang: Lang }) {
  const t=copy[lang], input=useRef<HTMLInputElement>(null), versionInput=useRef<HTMLInputElement>(null);
  const [files,setFiles]=useState<StoredFile[]>([]),[projects,setProjects]=useState<Project[]>([]);
  const [projectId,setProjectId]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState("");
  const [query,setQuery]=useState(""),[searching,setSearching]=useState(false);
  const [preview,setPreview]=useState<StoredFile|null>(null),[previewUrl,setPreviewUrl]=useState("");
  const [text,setText]=useState(""),[analysis,setAnalysis]=useState<DrawingAnalysis|null>(null);
  const [versions,setVersions]=useState<StoredFile[]>([]),[versionTarget,setVersionTarget]=useState<StoredFile|null>(null);

  async function refresh(){const [nextFiles,nextProjects]=await Promise.all([listFiles(),listProjects()]);setFiles(nextFiles);setProjects(nextProjects.items);}
  useEffect(()=>{void refresh().catch((e:unknown)=>setError(e instanceof Error?e.message:t.error));},[]);
  useEffect(()=>()=>{if(previewUrl)URL.revokeObjectURL(previewUrl);},[previewUrl]);

  async function upload(selected:File){
    setBusy(true);setError("");
    try{await uploadFile(selected,projectId.trim()||undefined);await refresh();}
    catch(e){setError(e instanceof Error?e.message:t.error);}
    finally{setBusy(false);if(input.current)input.current.value="";}
  }
  async function download(item:StoredFile){
    setError("");
    try{const blob=await downloadFile(item.id),url=URL.createObjectURL(blob),anchor=document.createElement("a");
      anchor.href=url;anchor.download=item.original_name;anchor.click();window.setTimeout(()=>URL.revokeObjectURL(url),1000);}
    catch(e){setError(e instanceof Error?e.message:t.error);}
  }
  async function openPreview(item:StoredFile){
    setError("");setText("");setAnalysis(null);
    try{const blob=await previewFile(item.id);setPreviewUrl(URL.createObjectURL(blob));setPreview(item);}
    catch(e){setError(e instanceof Error?e.message:t.error);}
  }
  async function remove(item:StoredFile){
    if(!window.confirm(t.confirm))return;
    try{await deleteFile(item.id);if(preview?.id===item.id){setPreview(null);setPreviewUrl("");}
      await refresh();if(versionTarget?.id===item.id){setVersionTarget(null);setVersions([]);}}
    catch(e){setError(e instanceof Error?e.message:t.error);}
  }
  async function runSearch(event:FormEvent<HTMLFormElement>){
    event.preventDefault();if(query.trim().length<2){await refresh();return;}
    setSearching(true);setError("");
    try{setFiles(await searchFiles(query.trim()));}
    catch(e){setError(e instanceof Error?e.message:t.error);}
    finally{setSearching(false);}
  }
  async function runExtraction(item:StoredFile){
    setError("");setAnalysis(null);
    try{const result=await extractFile(item.id,true);setText(result.text||(result.status==="ocr_unavailable"?t.ocrUnavailable:""));await refresh();}
    catch(e){setError(e instanceof Error?e.message:t.error);}
  }
  async function runAnalysis(item:StoredFile){
    setError("");setText("");
    try{setAnalysis(await analyzeDrawing(item.id));await refresh();}
    catch(e){setError(e instanceof Error?e.message:t.error);}
  }
  async function openVersions(item:StoredFile){
    setError("");setVersionTarget(item);
    try{setVersions(await listFileVersions(item.id));}
    catch(e){setError(e instanceof Error?e.message:t.error);}
  }
  async function addVersion(selected:File){
    if(!versionTarget)return;setBusy(true);setError("");
    try{await uploadFileVersion(versionTarget.id,selected);setVersions(await listFileVersions(versionTarget.id));await refresh();}
    catch(e){setError(e instanceof Error?e.message:t.error);}
    finally{setBusy(false);if(versionInput.current)versionInput.current.value="";}
  }
  async function restoreVersion(version:StoredFile){
    if(!versionTarget||!window.confirm(t.restoreConfirm))return;
    try{await restoreFileVersion(versionTarget.id,version.id);setVersions(await listFileVersions(versionTarget.id));await refresh();}
    catch(e){setError(e instanceof Error?e.message:t.error);}
  }

  return <div className="content">
    <div className="section-title"><div><small>WANGER / DOCUMENT CENTER</small><h2>{t.title}</h2><p>{t.intro}</p></div></div>
    <section className="form">
      <label>{t.project}<select value={projectId} onChange={e=>setProjectId(e.target.value)}>
        <option value="">{lang==="fa"?"بدون اتصال به پروژه":"No project association"}</option>
        {projects.map(project=><option key={project.id} value={project.id}>{project.name}</option>)}
      </select></label>
      <input ref={input} type="file" accept="application/pdf,image/jpeg,image/png,image/webp" disabled={busy}
        onChange={e=>{const f=e.target.files?.[0];if(f)void upload(f);}}/>
      <button className="primary" type="button" disabled={busy} onClick={()=>input.current?.click()}>{busy?t.busy:t.upload}<span>↗</span></button>
      <small className="muted">{t.limit}</small>
    </section>
    {error&&<div className="error">{error}</div>}
    <form className="form" onSubmit={e=>void runSearch(e)}>
      <label>{t.search}<input value={query} minLength={2} maxLength={100} onChange={e=>setQuery(e.target.value)} placeholder={lang==="fa"?"مثلاً پلان، مقطع، نام پروژه…":"e.g. floor plan, section, project name…"}/></label>
      <div><button className="primary compact" type="submit" disabled={searching}>{searching?t.busy:t.searchButton}</button>
      <button className="link" type="button" onClick={()=>{setQuery("");void refresh();}}>{t.clear}</button></div>
    </form>
    <div className="section-title"><div><small>PRIVATE LIBRARY</small><h2>{t.all}</h2></div></div>
    <section className="sessions">
      {files.map(item=><div className="session" key={item.id}>
        <div><b>{item.original_name} · v{item.version_number}</b>
          <small>{item.content_type} · {(item.size_bytes/1024/1024).toFixed(2)} MiB · {t.status}: {item.extraction_status}</small>
          <small>{new Date(item.created_at).toLocaleString(lang==="fa"?"fa-IR":"en-US")}{item.page_count?" · "+t.pageCount+": "+item.page_count:""}</small></div>
        <div>
          <button className="link" onClick={()=>void openPreview(item)}>{t.preview}</button>
          <button className="link" onClick={()=>void runExtraction(item)}>{t.extract}</button>
          <button className="link" onClick={()=>void runAnalysis(item)}>{t.analyze}</button>
          <button className="link" onClick={()=>void openVersions(item)}>{t.versions}</button>
          <button className="link" onClick={()=>void download(item)}>{t.download}</button>
          <button className="link danger-link" onClick={()=>void remove(item)}>{t.remove}</button>
        </div>
      </div>)}
      {files.length===0&&<p className="muted">{t.empty}</p>}
    </section>
    {preview&&previewUrl&&<section className="result" style={{marginTop:18}}>
      <div className="section-title"><div><small>DOCUMENT PREVIEW</small><h2>{preview.original_name}</h2></div>
        <button className="link" onClick={()=>{setPreview(null);setPreviewUrl("");}}>{t.close}</button></div>
      {preview.content_type==="application/pdf"
        ?<iframe title={preview.original_name} src={previewUrl} style={{width:"100%",height:"650px",border:0,background:"#fff"}}/>
        :<img src={previewUrl} alt={preview.original_name} style={{display:"block",maxWidth:"100%",maxHeight:"650px",margin:"auto",objectFit:"contain"}}/>}
    </section>}
    {text&&<section className="result" style={{marginTop:18}}><h3>{t.text}</h3><pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere",maxHeight:450,overflow:"auto"}}>{text}</pre></section>}
    {analysis&&<section className="result" style={{marginTop:18}}><h3>{t.analysis}</h3>
      <pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere",maxHeight:450,overflow:"auto"}}>{JSON.stringify(analysis.analysis,null,2)}</pre>
    </section>}
    {versionTarget&&<section className="result" style={{marginTop:18}}>
      <div className="section-title"><div><small>VERSION CONTROL</small><h2>{versionTarget.original_name}</h2></div>
        <button className="link" onClick={()=>{setVersionTarget(null);setVersions([]);}}>{t.close}</button></div>
      <button className="primary compact" type="button" disabled={busy} onClick={()=>versionInput.current?.click()}>{t.versionUpload}</button>
      <input ref={versionInput} hidden type="file" accept="application/pdf,image/jpeg,image/png,image/webp"
        onChange={e=>{const f=e.target.files?.[0];if(f)void addVersion(f);}}/>
      {versions.length===0?<p className="muted">{t.noVersions}</p>:versions.map(version=><div className="session" key={version.id}>
        <div><b>v{version.version_number} · {version.original_name}</b><small>{new Date(version.created_at).toLocaleString(lang==="fa"?"fa-IR":"en-US")} · {version.sha256.slice(0,12)}</small></div>
        {version.id!==versionTarget.id&&<button className="link" onClick={()=>void restoreVersion(version)}>{t.restore}</button>}
      </div>)}
    </section>}
  </div>;
}
