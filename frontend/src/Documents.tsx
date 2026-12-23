import { useEffect, useRef, useState } from "react";
import { deleteFile, downloadFile, listFiles, listProjects, uploadFile, type StoredFile, type Project } from "./api";

type Lang = "en" | "fa";
const copy = {
  en: { title: "Documents & files", intro: "Private project documents, protected by your Wanger account.", upload: "Upload PDF or image", project: "Project association", all: "All files", empty: "No files uploaded yet.", download: "Download", remove: "Delete", limit: "PDF, JPEG, PNG or WebP · maximum 20 MiB per file", error: "File operation failed.", confirm: "Delete this file permanently?", busy: "Uploading…" },
  fa: { title: "اسناد و فایل‌ها", intro: "اسناد خصوصی پروژه، محافظت‌شده با حساب وانگر.", upload: "بارگذاری PDF یا تصویر", project: "اتصال به پروژه (اختیاری)", all: "همه فایل‌ها", empty: "هنوز فایلی بارگذاری نشده است.", download: "دریافت", remove: "حذف", limit: "PDF، JPEG، PNG یا WebP · حداکثر ۲۰ مگابایت برای هر فایل", error: "عملیات فایل ناموفق بود.", confirm: "این فایل برای همیشه حذف شود؟", busy: "در حال بارگذاری…" },
};

export default function Documents({ lang }: { lang: Lang }) {
  const t = copy[lang];
  const input = useRef<HTMLInputElement>(null);
  const [files, setFiles] = useState<StoredFile[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function refresh() {
    const [nextFiles, nextProjects] = await Promise.all([listFiles(), listProjects()]);
    setFiles(nextFiles);
    setProjects(nextProjects.items);
  }
  useEffect(() => { void refresh().catch((e: unknown) => setError(e instanceof Error ? e.message : t.error)); }, []);

  async function upload(selected: File) {
    setBusy(true); setError("");
    try { await uploadFile(selected, projectId.trim() || undefined); await refresh(); }
    catch (e) { setError(e instanceof Error ? e.message : t.error); }
    finally { setBusy(false); if (input.current) input.current.value = ""; }
  }

  async function download(item: StoredFile) {
    setError("");
    try {
      const blob = await downloadFile(item.id);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url; anchor.download = item.original_name; anchor.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function remove(item: StoredFile) {
    if (!window.confirm(t.confirm)) return;
    try { await deleteFile(item.id); await refresh(); }
    catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  return <div className="content">
    <div className="section-title"><div><small>WANGER / STORAGE</small><h2>{t.title}</h2><p>{t.intro}</p></div></div>
    <section className="form">
      <label>{t.project}<select value={projectId} onChange={(e) => setProjectId(e.target.value)}><option value="">{lang === "fa" ? "بدون اتصال به پروژه" : "No project association"}</option>{projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}</select></label>
      <input ref={input} type="file" accept="application/pdf,image/jpeg,image/png,image/webp" disabled={busy} onChange={(e) => { const f=e.target.files?.[0]; if(f) void upload(f); }} />
      <button className="primary" type="button" disabled={busy} onClick={() => input.current?.click()}>{busy?t.busy:t.upload}<span>↗</span></button>
      <small className="muted">{t.limit}</small>
    </section>
    {error&&<div className="error">{error}</div>}
    <div className="section-title"><div><small>PRIVATE LIBRARY</small><h2>{t.all}</h2></div></div>
    <section className="sessions">{files.map((item)=><div className="session" key={item.id}>
      <div><b>{item.original_name}</b><small>{item.content_type} · {(item.size_bytes/1024/1024).toFixed(2)} MiB</small><small>{new Date(item.created_at).toLocaleString(lang==="fa"?"fa-IR":"en-US")}</small></div>
      <div><button className="link" onClick={()=>void download(item)}>{t.download}</button> <button className="link danger-link" onClick={()=>void remove(item)}>{t.remove}</button></div>
    </div>)}{files.length===0&&<p className="muted">{t.empty}</p>}</section>
  </div>;
}
