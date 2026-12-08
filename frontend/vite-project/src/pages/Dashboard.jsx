import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Navbar from "../components/Navbar";
import NoteCard from "../components/Notecard";
import { getCatalog, getDashboard } from "../service/noteService";
import { getErrorMessage } from "../service/api";

export default function Dashboard() {
  const [dashboard, setDashboard] = useState(null); const [catalog, setCatalog] = useState(null);
  const [loading, setLoading] = useState(true); const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([getDashboard(), getCatalog()]).then(([mine, lookup]) => { setDashboard(mine.data); setCatalog(lookup.data); })
      .catch((requestError) => setError(getErrorMessage(requestError, "Unable to load your dashboard.")))
      .finally(() => setLoading(false));
  }, []);

  const notes = dashboard?.notes || [];
  const pending = notes.filter((note) => note.status === "pending").length;
  const approved = notes.filter((note) => note.status === "approved").length;

  return <><Navbar /><main className="dashboard-layout"><div className="page-wrap">
    {loading ? <div className="empty-state">Loading your dashboard…</div> : error ? <div className="message error">{error}</div> : <>
      <section className="student-head"><div><span className="eyebrow">Your VTUHub space</span><h1>Hi, {dashboard.student.username}</h1><p className="muted" style={{margin:0}}>{dashboard.student.email}</p></div><Link className="button button-primary" to="/upload">Upload notes →</Link></section>
      <section className="dashboard-stats"><div className="dashboard-stat"><strong>{notes.length}</strong>Your uploads</div><div className="dashboard-stat"><strong>{pending}</strong>Awaiting review</div><div className="dashboard-stat"><strong>{approved}</strong>Approved and shared</div></section>
      <div className="section-heading"><div><span className="eyebrow">Your contributions</span><h2>Uploaded notes</h2></div></div>
      {notes.length ? <div className="note-grid">{notes.map((note) => <NoteCard key={note.id} note={note} catalog={catalog} />)}</div> : <div className="empty-state">You haven’t uploaded notes yet. <Link to="/upload" style={{color:"#93c5fd"}}>Share your first set →</Link></div>}
    </>}
  </div></main></>;
}
