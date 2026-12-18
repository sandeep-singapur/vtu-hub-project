import { Link } from "react-router-dom";

export default function NoteCard({ note, catalog }) {
  const subject = note.subject_name || catalog?.subjects?.find((item) => item.id === note.subject)?.subject_code || note.subject_code || "Study material";
  const semester = catalog?.semesters?.find((item) => item.id === note.semseter)?.number || note.semseter || "—";
  const branch = catalog?.branches?.find((item) => item.id === note.branch_name)?.name;
  const fileType = (note.file || "PDF").split(".").pop()?.toUpperCase() || "FILE";
  const canOpen = !note.status || note.status === "approved";

  return <article className="note-card">
    <div className="note-card-top"><span className="file-badge">{fileType.slice(0,4)}</span>{note.status && <span className="status-pill">{note.status}</span>}</div>
    <h3>{note.title || "Study notes"}</h3>
    <span className="subject-line">{subject}</span>
    {note.module_number && <span className="status-pill" style={{alignSelf:"flex-start",marginTop:8}}>Module {note.module_number}</span>}
    <p className="description">{note.description || "Student-shared notes for your next study session."}</p>
    <div className="note-meta"><span>Semester {semester}</span>{branch && <span>{branch}</span>}<span>{note.view_count ?? 0} views</span></div>
    {canOpen ? <Link className="button button-quiet" to={`/notes/${note.id}`}>View note <span aria-hidden="true">→</span></Link> : <span className="button button-plain" aria-disabled="true">Hidden until approved</span>}
  </article>;
}
