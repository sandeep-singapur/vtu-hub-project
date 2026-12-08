import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import NoteCard from "../components/Notecard";
import { getCatalog, getNotes, searchNotes } from "../service/noteService";
import { getErrorMessage } from "../service/api";

function NotesFilters({ initial, catalog, onApply, onClear }) {
  const [search, setSearch] = useState(initial.search || "");
  const [semester, setSemester] = useState(initial.semester || "");
  const [branch, setBranch] = useState(initial.branch || "");
  return <form className="notes-toolbar" onSubmit={(event) => { event.preventDefault(); onApply({ search: search.trim(), semester, branch }); }}>
    <input className="filter-control search-wide" type="search" aria-label="Search notes" placeholder="Title, subject, description, or code" value={search} onChange={(event) => setSearch(event.target.value)} />
    <select className="filter-control" aria-label="Filter by semester" value={semester} onChange={(event) => setSemester(event.target.value)}><option value="">All semesters</option>{catalog.semesters.map((item) => <option key={item.id} value={item.number}>Semester {item.number}</option>)}</select>
    <select className="filter-control" aria-label="Filter by branch" value={branch} onChange={(event) => setBranch(event.target.value)}><option value="">All branches</option>{catalog.branches.map((item) => <option key={item.id} value={item.name}>{item.name}</option>)}</select>
    <button className="button button-primary" type="submit">Search</button>
    <button className="button button-plain" type="button" onClick={onClear}>Clear</button>
  </form>;
}

function NotesResults({ query, catalog }) {
  const [notes, setNotes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const params = new URLSearchParams(query);
    const values = { search: params.get("search") || "", semester: params.get("semester") || "", branch: params.get("branch") || "" };
    const load = async () => {
      try {
        const response = values.search || values.semester || values.branch ? await searchNotes(values) : await getNotes();
        if (active) setNotes(Array.isArray(response.data) ? response.data : response.data.results || []);
      } catch (requestError) { if (active) setError(getErrorMessage(requestError, "Unable to load notes. Please try again.")); }
      finally { if (active) setLoading(false); }
    };
    load();
    return () => { active = false; };
  }, [query]);

  return loading ? <div className="empty-state">Loading approved notes…</div> : error ? <div className="message error">{error}</div> : notes.length ? <div className="note-grid">{notes.map((note) => <NoteCard key={note.id} note={note} catalog={catalog} />)}</div> : <div className="empty-state">No notes match these filters. Try another subject or clear the filters.</div>;
}

export default function NotesList() {
  const [searchParams, setSearchParams] = useSearchParams();
  const query = searchParams.toString();
  const [catalog, setCatalog] = useState({ subjects: [], semesters: [], branches: [] });
  useEffect(() => { getCatalog().then(({ data }) => setCatalog(data)).catch(() => {}); }, []);

  const apply = (values) => setSearchParams(Object.fromEntries(Object.entries(values).filter(([, value]) => value)));
  const clear = () => setSearchParams({});
  const initial = Object.fromEntries(new URLSearchParams(query));

  return <>
    <Navbar />
    <main className="notes-layout"><div className="page-wrap">
      <span className="eyebrow">Find your next useful resource</span>
      <div className="section-heading"><div><h1 style={{fontSize:"clamp(32px,5vw,45px)",margin:"0 0 8px",letterSpacing:"-1.5px"}}>Explore notes</h1><p className="muted" style={{margin:0}}>Browse approved notes shared by students across VTU.</p></div></div>
      <NotesFilters key={query} initial={initial} catalog={catalog} onApply={apply} onClear={clear} />
      <NotesResults key={query} query={query} catalog={catalog} />
    </div></main>
  </>;
}
