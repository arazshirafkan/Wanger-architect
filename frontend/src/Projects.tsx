import { useEffect, useState, type FormEvent } from "react";
import {
  archiveProject,
  downloadFile,
  createProject,
  getProjectDashboard,
  getProjectReport,
  listProjectActivity,
  listProjectDocuments,
  listSubprojects,
  createProjectNote,
  createProjectTask,
  deleteProjectNote,
  deleteProjectTask,
  listProjectNotes,
  listProjects,
  listProjectTasks,
  restoreProject,
  updateProject,
  updateProjectTask,
  type Project,
  type ProjectNote,
  type ProjectTask,
  type ProjectDashboard,
  type ProjectReport,
  type ProjectActivity,
  type ProjectDocument,
} from "./api";

type Lang = "en" | "fa";
const copy = {
  en: {
    title: "Projects", intro: "Keep project details, notes and tasks in one workspace.",
    create: "Create project", save: "Save changes", remove: "Delete", name: "Project name", location: "Location",
    type: "Building type", description: "Description", active: "Active projects",
    archived: "Show archived", archive: "Archive", restore: "Restore",
    notes: "Project notes", noteTitle: "Note title", noteBody: "Write a project note",
    addNote: "Add note", tasks: "Tasks", taskTitle: "Task title", addTask: "Add task",
    priority: "Priority", low: "Low", normal: "Normal", high: "High",
    todo: "To do", in_progress: "In progress", done: "Done",
    empty: "No projects yet. Create the first one.", select: "Select a project to see its notes and tasks.",
    error: "Could not load projects.", noNotes: "No notes yet.", noTasks: "No tasks yet.",
  },
  fa: {
    title: "پروژه‌ها", intro: "اطلاعات، یادداشت‌ها و وظایف پروژه را یک‌جا مدیریت کن.",
    create: "ایجاد پروژه", save: "ذخیره تغییرات", remove: "حذف", name: "نام پروژه", location: "موقعیت", type: "نوع ساختمان",
    description: "توضیحات", active: "پروژه‌های فعال", archived: "نمایش بایگانی",
    archive: "بایگانی", restore: "بازیابی", notes: "یادداشت‌های پروژه",
    noteTitle: "عنوان یادداشت", noteBody: "یادداشت پروژه را بنویس", addNote: "افزودن یادداشت",
    tasks: "وظایف", taskTitle: "عنوان وظیفه", addTask: "افزودن وظیفه",
    priority: "اولویت", low: "کم", normal: "معمولی", high: "زیاد",
    todo: "برای انجام", in_progress: "در حال انجام", done: "انجام‌شده",
    empty: "هنوز پروژه‌ای وجود ندارد. اولین پروژه را ایجاد کن.",
    select: "برای مشاهده یادداشت‌ها و وظایف، یک پروژه انتخاب کن.",
    error: "بارگذاری پروژه‌ها ناموفق بود.", noNotes: "هنوز یادداشتی ثبت نشده.", noTasks: "هنوز وظیفه‌ای ثبت نشده.",
  },
};

export default function Projects({ lang }: { lang: Lang }) {
  const t = copy[lang];
  const [projects, setProjects] = useState<Project[]>([]);
  const [dashboard, setDashboard] = useState<ProjectDashboard | null>(null);
  const [report, setReport] = useState<ProjectReport | null>(null);
  const [subprojects, setSubprojects] = useState<Project[]>([]);
  const [documents, setDocuments] = useState<ProjectDocument[]>([]);
  const [activity, setActivity] = useState<ProjectActivity[]>([]);
  const [subprojectName, setSubprojectName] = useState("");
  const [projectStart, setProjectStart] = useState("");
  const [projectDue, setProjectDue] = useState("");
  const [taskStart, setTaskStart] = useState("");
  const [taskDue, setTaskDue] = useState("");
  const [taskEstimate, setTaskEstimate] = useState("");
  const [actualHours, setActualHours] = useState<Record<string,string>>({});
  const [selected, setSelected] = useState<Project | null>(null);
  const [notes, setNotes] = useState<ProjectNote[]>([]);
  const [tasks, setTasks] = useState<ProjectTask[]>([]);
  const [includeArchived, setIncludeArchived] = useState(false);
  const [name, setName] = useState("");
  const [location, setLocation] = useState("");
  const [buildingType, setBuildingType] = useState("");
  const [description, setDescription] = useState("");
  const [noteTitle, setNoteTitle] = useState("");
  const [noteBody, setNoteBody] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [priority, setPriority] = useState<"low" | "normal" | "high">("normal");
  const [editName, setEditName] = useState("");
  const [editLocation, setEditLocation] = useState("");
  const [editBuildingType, setEditBuildingType] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editStart, setEditStart] = useState("");
  const [editDue, setEditDue] = useState("");
  const [editStatus, setEditStatus] = useState<"active" | "paused" | "completed">("active");
  const [error, setError] = useState("");

  async function refreshProjects(keepId?: string) {
    const result = await listProjects(includeArchived);
    setProjects(result.items);
    const next = result.items.find((item) => item.id === (keepId ?? selected?.id)) ?? null;
    setSelected(next);
    if (next) {
      setEditName(next.name); setEditLocation(next.location ?? "");
      setEditBuildingType(next.building_type ?? ""); setEditDescription(next.description ?? "");
      setEditStart(next.start_at ? new Date(next.start_at).toISOString().slice(0,10) : "");
      setEditDue(next.due_at ? new Date(next.due_at).toISOString().slice(0,10) : "");
      setEditStatus(next.status === "archived" ? "active" : next.status);
      await refreshDetails(next.id);
    }
    else { setNotes([]); setTasks([]); }
  }

  async function refreshDetails(id: string) {
    const [nextNotes, nextTasks, nextSubprojects, nextDocuments, nextActivity, nextReport, nextDashboard] = await Promise.all([
      listProjectNotes(id),
      listProjectTasks(id),
      listSubprojects(id),
      listProjectDocuments(id),
      listProjectActivity(id),
      getProjectReport(id),
      getProjectDashboard(),
    ]);
    setNotes(nextNotes);
    setTasks(nextTasks);
    setSubprojects(nextSubprojects);
    setDocuments(nextDocuments);
    setActivity(nextActivity);
    setReport(nextReport);
    setDashboard(nextDashboard);
  }

  useEffect(() => {
    void Promise.all([
      refreshProjects(),
      getProjectDashboard().then(setDashboard),
    ]).catch((e: unknown) => setError(e instanceof Error ? e.message : t.error));
  }, [includeArchived]);

  async function submitProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    try {
      const project = await createProject({
        name: name.trim(), location: location.trim() || undefined,
        building_type: buildingType.trim() || undefined,
        description: description.trim() || undefined,
        start_at: projectStart ? new Date(projectStart + "T12:00:00").toISOString() : undefined,
        due_at: projectDue ? new Date(projectDue + "T12:00:00").toISOString() : undefined,
      });
      setName(""); setLocation(""); setBuildingType(""); setDescription(""); setProjectStart(""); setProjectDue("");
      await refreshProjects(project.id);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function selectProject(project: Project) {
    setSelected(project);
    setEditName(project.name); setEditLocation(project.location ?? "");
    setEditBuildingType(project.building_type ?? ""); setEditDescription(project.description ?? "");
    setEditStart(project.start_at ? new Date(project.start_at).toISOString().slice(0,10) : "");
    setEditDue(project.due_at ? new Date(project.due_at).toISOString().slice(0,10) : "");
    setEditStatus(project.status === "archived" ? "active" : project.status);
    setError("");
    try { await refreshDetails(project.id); }
    catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function saveProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    try {
      const updated = await updateProject(selected.id, {
        name: editName.trim(), location: editLocation.trim() || null,
        building_type: editBuildingType.trim() || null,
        description: editDescription.trim() || null,
        start_at: editStart ? new Date(editStart + "T12:00:00").toISOString() : null,
        due_at: editDue ? new Date(editDue + "T12:00:00").toISOString() : null,
        status: editStatus,
      });
      setSelected(updated);
      await refreshProjects(updated.id);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function removeNote(note: ProjectNote) {
    if (!selected) return;
    try { await deleteProjectNote(selected.id, note.id); await refreshDetails(selected.id); }
    catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function removeTask(task: ProjectTask) {
    if (!selected) return;
    try { await deleteProjectTask(selected.id, task.id); await refreshDetails(selected.id); }
    catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function submitNote(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    try {
      await createProjectNote(selected.id, {title: noteTitle.trim(), body: noteBody.trim()});
      setNoteTitle(""); setNoteBody("");
      await refreshDetails(selected.id);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function submitTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    try {
      await createProjectTask(selected.id, {
        title: taskTitle.trim(), priority,
        start_at: taskStart ? new Date(taskStart + "T12:00:00").toISOString() : undefined,
        due_at: taskDue ? new Date(taskDue + "T12:00:00").toISOString() : undefined,
        estimated_hours: taskEstimate ? Number(taskEstimate) : undefined,
      });
      setTaskTitle(""); setTaskStart(""); setTaskDue(""); setTaskEstimate("");
      await refreshDetails(selected.id);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function changeTaskStatus(task: ProjectTask, status: "todo" | "in_progress" | "done") {
    if (!selected) return;
    try {
      await updateProjectTask(selected.id, task.id, {status});
      await refreshDetails(selected.id);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function downloadDocument(id:string, name:string) {
    try {
      const blob = await downloadFile(id);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url; anchor.download = name; anchor.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function submitSubproject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    try {
      await createProject({name:subprojectName.trim(),parent_project_id:selected.id});
      setSubprojectName("");
      await refreshProjects(selected.id);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function toggleArchive(project: Project) {
    try {
      if (project.archived_at) await restoreProject(project.id);
      else await archiveProject(project.id);
      await refreshProjects(project.id);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  return (
    <div className="content projects-page">
      <div className="section-title"><div><small>WANGER / WORKSPACE</small><h2>{t.title}</h2><p>{t.intro}</p></div></div>
      {error && <p className="warning" role="alert">{error}</p>}
      <form className="form project-create" onSubmit={(event) => void submitProject(event)}>
        <h3>{t.create}</h3>
        <label>{t.name}<input required maxLength={160} value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label>{t.location}<input maxLength={160} value={location} onChange={(e) => setLocation(e.target.value)} /></label>
        <label>{t.type}<input maxLength={80} value={buildingType} onChange={(e) => setBuildingType(e.target.value)} /></label>
        <label>{t.description}<textarea maxLength={10000} rows={2} value={description} onChange={(e) => setDescription(e.target.value)} /></label>
        <div className="schedule-fields">
          <label>{lang === "fa" ? "تاریخ شروع" : "Start date"}<input type="date" value={projectStart} onChange={(e) => setProjectStart(e.target.value)} /></label>
          <label>{lang === "fa" ? "تاریخ پایان" : "Due date"}<input type="date" min={projectStart || undefined} value={projectDue} onChange={(e) => setProjectDue(e.target.value)} /></label>
        </div>
        <button className="primary" type="submit">{t.create}</button>
      </form>
      {dashboard && <section className="phase-e-dashboard" aria-label={lang === "fa" ? "داشبورد مدیریتی" : "Management dashboard"}>
        <div className="phase-e-stat"><small>{lang === "fa" ? "پروژه‌ها" : "Projects"}</small><b>{dashboard.total_projects}</b><span>{lang === "fa" ? "فعال " + dashboard.active_projects : dashboard.active_projects + " active"}</span></div>
        <div className="phase-e-stat"><small>{lang === "fa" ? "کل وظایف" : "Total tasks"}</small><b>{dashboard.total_tasks}</b><span>{lang === "fa" ? dashboard.done_tasks + " انجام‌شده" : dashboard.done_tasks + " completed"}</span></div>
        <div className="phase-e-stat"><small>{lang === "fa" ? "پیشرفت کلی" : "Overall progress"}</small><b>{dashboard.completion_percent}%</b><span>{lang === "fa" ? dashboard.in_progress_tasks + " در حال انجام" : dashboard.in_progress_tasks + " in progress"}</span></div>
        <div className="phase-e-stat"><small>{lang === "fa" ? "عقب‌افتاده" : "Overdue"}</small><b>{dashboard.overdue_tasks}</b><span>{lang === "fa" ? "وظیفه نیازمند پیگیری" : "Tasks need attention"}</span></div>
        {dashboard.upcoming_tasks.length > 0 && <div className="phase-e-upcoming"><small>{lang === "fa" ? "موعدهای نزدیک" : "Upcoming deadlines"}</small>{dashboard.upcoming_tasks.slice(0,5).map((task) => <div key={task.id}><b>{task.title}</b><span>{task.due_at ? new Date(task.due_at).toLocaleDateString() : ""}</span></div>)}</div>}
      </section>}
      <div className="section-title">
        <div><small>{t.active}</small><h2>{projects.length}</h2></div>
        <label className="archive-toggle"><input type="checkbox" checked={includeArchived} onChange={(e) => setIncludeArchived(e.target.checked)} /> {t.archived}</label>
      </div>
      <div className="project-layout">
        <section className="project-list">
          {projects.length === 0 && <p className="muted">{t.empty}</p>}
          {projects.map((project) => (
            <article className={selected?.id === project.id ? "project-card selected" : "project-card"} key={project.id}>
              <button className="project-select" onClick={() => void selectProject(project)}>
                <b>{project.name}</b>
                <small>{[project.location, project.building_type, project.status].filter(Boolean).join(" · ")}</small>
              </button>
              <button className="link" onClick={() => void toggleArchive(project)}>
                {project.archived_at ? t.restore : t.archive}
              </button>
            </article>
          ))}
        </section>
        <section className="project-detail">
          {!selected ? <div className="empty"><p>{t.select}</p></div> : <>
            <h2>{selected.name}</h2>
            {selected.description && <p className="muted">{selected.description}</p>}
            {report && <section className="phase-e-report">
              <div><small>{lang === "fa" ? "پیشرفت پروژه" : "Project progress"}</small><b>{report.completion_percent}%</b></div>
              <div className="phase-e-progress"><span style={{width:report.completion_percent + "%"}} /></div>
              <p>{report.done_tasks} / {report.total_tasks} {lang === "fa" ? "وظیفه تکمیل‌شده" : "tasks completed"} · {report.estimated_hours}h {lang === "fa" ? "برآورد" : "estimated"} · {report.actual_hours}h {lang === "fa" ? "واقعی" : "actual"}</p>
              <small>{report.documents_count} {lang === "fa" ? "سند" : "documents"} · {report.notes_count} {lang === "fa" ? "یادداشت" : "notes"} · {report.overdue_tasks} {lang === "fa" ? "عقب‌افتاده" : "overdue"}</small>
            </section>}
            <div className="project-section">
              <h3>{t.title}</h3>
              <form className="form compact-form" onSubmit={(event) => void saveProject(event)}>
                <label>{t.name}<input required maxLength={160} value={editName} onChange={(e) => setEditName(e.target.value)} /></label>
                <label>{t.location}<input maxLength={160} value={editLocation} onChange={(e) => setEditLocation(e.target.value)} /></label>
                <label>{t.type}<input maxLength={80} value={editBuildingType} onChange={(e) => setEditBuildingType(e.target.value)} /></label>
                <label>{t.description}<textarea maxLength={10000} rows={2} value={editDescription} onChange={(e) => setEditDescription(e.target.value)} /></label>
                <div className="schedule-fields">
                  <label>{lang === "fa" ? "تاریخ شروع" : "Start date"}<input type="date" value={editStart} onChange={(e) => setEditStart(e.target.value)} /></label>
                  <label>{lang === "fa" ? "تاریخ پایان" : "Due date"}<input type="date" min={editStart || undefined} value={editDue} onChange={(e) => setEditDue(e.target.value)} /></label>
                </div>
                <label>{lang === "fa" ? "وضعیت پروژه" : "Project status"}<select value={editStatus} onChange={(e) => setEditStatus(e.target.value as "active" | "paused" | "completed")}><option value="active">{lang === "fa" ? "فعال" : "Active"}</option><option value="paused">{lang === "fa" ? "متوقف" : "Paused"}</option><option value="completed">{lang === "fa" ? "تکمیل‌شده" : "Completed"}</option></select></label>
                <button className="primary" type="submit" disabled={Boolean(selected.archived_at)}>{t.save}</button>
              </form>
            </div>
            <div className="project-section">
              <h3>{t.notes}</h3>
              <form className="form compact-form" onSubmit={(event) => void submitNote(event)}>
                <label>{t.noteTitle}<input required maxLength={160} value={noteTitle} onChange={(e) => setNoteTitle(e.target.value)} /></label>
                <label>{t.noteBody}<textarea required maxLength={20000} rows={3} value={noteBody} onChange={(e) => setNoteBody(e.target.value)} /></label>
                <button className="primary" type="submit" disabled={Boolean(selected.archived_at)}>{t.addNote}</button>
              </form>
              {notes.length === 0 ? <p className="muted">{t.noNotes}</p> : notes.map((note) => <article className="project-note" key={note.id}><div className="project-note-head"><b>{note.title}</b><button className="link danger-link" disabled={Boolean(selected.archived_at)} onClick={() => void removeNote(note)}>{t.remove}</button></div><p>{note.body}</p></article>)}
            </div>
            <div className="project-section">
              <h3>{lang === "fa" ? "زیرپروژه‌ها" : "Subprojects"}</h3>
              <form className="form compact-form" onSubmit={(event) => void submitSubproject(event)}>
                <label>{lang === "fa" ? "نام زیرپروژه" : "Subproject name"}<input required maxLength={160} value={subprojectName} onChange={(e) => setSubprojectName(e.target.value)} /></label>
                <button className="primary" type="submit" disabled={Boolean(selected.archived_at) || Boolean(selected.parent_project_id)}>{lang === "fa" ? "افزودن زیرپروژه" : "Add subproject"}</button>
              </form>
              {subprojects.map((child) => <article className="project-note" key={child.id}><b>{child.name}</b><small>{child.status}</small></article>)}
            </div>
            <div className="project-section">
              <h3>{t.tasks}</h3>
              <form className="form compact-form" onSubmit={(event) => void submitTask(event)}>
                <label>{t.taskTitle}<input required maxLength={200} value={taskTitle} onChange={(e) => setTaskTitle(e.target.value)} /></label>
                <label>{t.priority}<select value={priority} onChange={(e) => setPriority(e.target.value as "low" | "normal" | "high")}><option value="low">{t.low}</option><option value="normal">{t.normal}</option><option value="high">{t.high}</option></select></label>
                <div className="schedule-fields">
                  <label>{lang === "fa" ? "شروع" : "Start"}<input type="date" value={taskStart} onChange={(e) => setTaskStart(e.target.value)} /></label>
                  <label>{lang === "fa" ? "مهلت" : "Due"}<input type="date" min={taskStart || undefined} value={taskDue} onChange={(e) => setTaskDue(e.target.value)} /></label>
                </div>
                <label>{lang === "fa" ? "ساعت تخمینی" : "Estimated hours"}<input type="number" min="0" max="100000" step="0.25" value={taskEstimate} onChange={(e) => setTaskEstimate(e.target.value)} /></label>
                <button className="primary" type="submit" disabled={Boolean(selected.archived_at)}>{t.addTask}</button>
              </form>
              {tasks.length === 0 ? <p className="muted">{t.noTasks}</p> : tasks.map((task) => (
                <article className="project-task" key={task.id}>
                  <div><b>{task.title}</b><small>{t[task.priority]} · {task.start_at ? new Date(task.start_at).toLocaleDateString() : ""} → {task.due_at ? new Date(task.due_at).toLocaleDateString() : ""} · {task.estimated_hours ?? "—"}h</small>
                    <label className="actual-hours-field">{lang === "fa" ? "ساعت واقعی" : "Actual hours"}<input aria-label={lang === "fa" ? "ساعت واقعی " + task.title : "Actual hours " + task.title} type="number" min="0" max="100000" step="0.25" value={actualHours[task.id] ?? (task.actual_hours === null ? "" : String(task.actual_hours))} disabled={Boolean(selected.archived_at)} onChange={(e) => setActualHours((current) => ({...current,[task.id]:e.target.value}))} onBlur={() => { const raw=actualHours[task.id]; if(raw!==undefined && raw!=="" && Number.isFinite(Number(raw))){ void updateProjectTask(selected.id,task.id,{actual_hours:Number(raw)}).then(()=>refreshDetails(selected.id)).catch((e:unknown)=>setError(e instanceof Error?e.message:t.error)); } }} /></label><button className="link danger-link" disabled={Boolean(selected.archived_at)} onClick={() => void removeTask(task)}>{t.remove}</button></div>
                  <select aria-label={task.title + " status"} value={task.status} disabled={Boolean(selected.archived_at)} onChange={(e) => void changeTaskStatus(task, e.target.value as "todo" | "in_progress" | "done")}>
                    <option value="todo">{t.todo}</option><option value="in_progress">{t.in_progress}</option><option value="done">{t.done}</option>
                  </select>
                </article>
              ))}
            </div>
            <div className="project-section">
              <h3>{lang === "fa" ? "اسناد پروژه" : "Project documents"}</h3>
              {documents.length === 0 ? <p className="muted">{lang === "fa" ? "سندی به این پروژه متصل نشده است." : "No documents are linked to this project."}</p> : documents.map((doc) => <article className="project-note" key={doc.id}><b>{doc.name}</b><small>{Math.ceil(doc.size_bytes / 1024)} KB · {new Date(doc.created_at).toLocaleDateString(lang === "fa" ? "fa-IR" : "en-US")}</small><button className="link" onClick={() => void downloadDocument(doc.id, doc.name)}>{lang === "fa" ? "دریافت سند" : "Download"}</button></article>)}
            </div>
            <div className="project-section">
              <h3>{lang === "fa" ? "فعالیت‌های اخیر" : "Recent activity"}</h3>
              {activity.length === 0 ? <p className="muted">—</p> : activity.map((item) => <article className="project-note" key={item.id}><b>{item.event_type}</b><small>{new Date(item.occurred_at).toLocaleString()}</small></article>)}
            </div>
          </>}
        </section>
      </div>
    </div>
  );
}
