import { useEffect, useState, type FormEvent } from "react";
import {
  archiveProject,
  createProject,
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
  const [error, setError] = useState("");

  async function refreshProjects(keepId?: string) {
    const result = await listProjects(includeArchived);
    setProjects(result.items);
    const next = result.items.find((item) => item.id === (keepId ?? selected?.id)) ?? null;
    setSelected(next);
    if (next) {
      setEditName(next.name); setEditLocation(next.location ?? "");
      setEditBuildingType(next.building_type ?? ""); setEditDescription(next.description ?? "");
      await refreshDetails(next.id);
    }
    else { setNotes([]); setTasks([]); }
  }

  async function refreshDetails(id: string) {
    const [nextNotes, nextTasks] = await Promise.all([
      listProjectNotes(id),
      listProjectTasks(id),
    ]);
    setNotes(nextNotes);
    setTasks(nextTasks);
  }

  useEffect(() => {
    void refreshProjects().catch((e: unknown) => setError(e instanceof Error ? e.message : t.error));
  }, [includeArchived]);

  async function submitProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    try {
      const project = await createProject({
        name: name.trim(), location: location.trim() || undefined,
        building_type: buildingType.trim() || undefined,
        description: description.trim() || undefined,
      });
      setName(""); setLocation(""); setBuildingType(""); setDescription("");
      await refreshProjects(project.id);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function selectProject(project: Project) {
    setSelected(project);
    setEditName(project.name); setEditLocation(project.location ?? "");
    setEditBuildingType(project.building_type ?? ""); setEditDescription(project.description ?? "");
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
      await createProjectTask(selected.id, {title: taskTitle.trim(), priority});
      setTaskTitle("");
      await refreshDetails(selected.id);
    } catch (e) { setError(e instanceof Error ? e.message : t.error); }
  }

  async function changeTaskStatus(task: ProjectTask, status: "todo" | "in_progress" | "done") {
    if (!selected) return;
    try {
      await updateProjectTask(selected.id, task.id, status);
      await refreshDetails(selected.id);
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
        <button className="primary" type="submit">{t.create}</button>
      </form>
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
            <div className="project-section">
              <h3>{t.title}</h3>
              <form className="form compact-form" onSubmit={(event) => void saveProject(event)}>
                <label>{t.name}<input required maxLength={160} value={editName} onChange={(e) => setEditName(e.target.value)} /></label>
                <label>{t.location}<input maxLength={160} value={editLocation} onChange={(e) => setEditLocation(e.target.value)} /></label>
                <label>{t.type}<input maxLength={80} value={editBuildingType} onChange={(e) => setEditBuildingType(e.target.value)} /></label>
                <label>{t.description}<textarea maxLength={10000} rows={2} value={editDescription} onChange={(e) => setEditDescription(e.target.value)} /></label>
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
              <h3>{t.tasks}</h3>
              <form className="form compact-form" onSubmit={(event) => void submitTask(event)}>
                <label>{t.taskTitle}<input required maxLength={200} value={taskTitle} onChange={(e) => setTaskTitle(e.target.value)} /></label>
                <label>{t.priority}<select value={priority} onChange={(e) => setPriority(e.target.value as "low" | "normal" | "high")}><option value="low">{t.low}</option><option value="normal">{t.normal}</option><option value="high">{t.high}</option></select></label>
                <button className="primary" type="submit" disabled={Boolean(selected.archived_at)}>{t.addTask}</button>
              </form>
              {tasks.length === 0 ? <p className="muted">{t.noTasks}</p> : tasks.map((task) => (
                <article className="project-task" key={task.id}>
                  <div><b>{task.title}</b><small>{t[task.priority]} · {task.due_at ? new Date(task.due_at).toLocaleDateString() : ""}</small><button className="link danger-link" disabled={Boolean(selected.archived_at)} onClick={() => void removeTask(task)}>{t.remove}</button></div>
                  <select aria-label={task.title + " status"} value={task.status} disabled={Boolean(selected.archived_at)} onChange={(e) => void changeTaskStatus(task, e.target.value as "todo" | "in_progress" | "done")}>
                    <option value="todo">{t.todo}</option><option value="in_progress">{t.in_progress}</option><option value="done">{t.done}</option>
                  </select>
                </article>
              ))}
            </div>
          </>}
        </section>
      </div>
    </div>
  );
}
