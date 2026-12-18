import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import NoteCard from "../components/Notecard";
import { getCatalog, getNotes, getModules, getModuleNotes, searchNotes } from "../service/noteService";
import { getErrorMessage } from "../service/api";

function NotesFilters({ initial, catalog, availableNotes, onApply, onClear }) {
  const [search, setSearch] = useState(initial.search || "");
  const [semester, setSemester] = useState(initial.semester || "");
  const [branch, setBranch] = useState(initial.branch || "");
  useEffect(() => {
    setSearch(initial.search || "");
    setSemester(initial.semester || "");
    setBranch(initial.branch || "");
  }, [initial.search, initial.semester, initial.branch]);
  const availableBranchIds = new Set(availableNotes.filter((note) => note.branch_name != null).map((note) => String(note.branch_name)));
  const semesters = Array.from({ length: 8 }, (_, index) => index + 1);
  const branches = catalog.branches.filter((item) => availableBranchIds.has(String(item.id)));
  return <form className="notes-toolbar" onSubmit={(event) => { event.preventDefault(); onApply({ search: search.trim(), semester, branch }); }}>
    <input className="filter-control search-wide" type="search" aria-label="Search notes" placeholder="Title, subject, description, or code" value={search} onChange={(event) => setSearch(event.target.value)} />
    <select className="filter-control" aria-label="Filter by semester" value={semester} onChange={(event) => setSemester(event.target.value)}><option value="">All semesters</option>{semesters.map((number) => <option key={number} value={number}>Semester {number}</option>)}</select>
    <select className="filter-control" aria-label="Filter by branch" value={branch} onChange={(event) => setBranch(event.target.value)}><option value="">All branches</option>{branch && !branches.some((item) => item.name === branch) && <option value={branch}>{branch}</option>}{branches.map((item) => <option key={item.id} value={item.name}>{item.name}</option>)}</select>
    <button className="button button-primary" type="submit">Search</button>
    <button className="button button-plain" type="button" onClick={onClear}>Clear</button>
  </form>;
}

function NotesResults({ query, catalog, onClear }) {
  const [notes, setNotes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const params = new URLSearchParams(query);
    const values = { search: params.get("search") || "", semester: params.get("semester") || "", branch: params.get("branch") || "", module: params.get("module") || "" };
    const load = async () => {
      try {
        const response = values.module ? await getModuleNotes(values.module) : values.search || values.semester || values.branch ? await searchNotes(values) : await getNotes();
        if (active) setNotes(Array.isArray(response.data) ? response.data : response.data.results || []);
      } catch (requestError) { if (active) setError(getErrorMessage(requestError, "Unable to load notes. Please try again.")); }
      finally { if (active) setLoading(false); }
    };
    load();
    return () => { active = false; };
  }, [query]);

  return loading ? <div className="empty-state">Loading approved notes…</div> : error ? <div className="message error">{error}</div> : notes.length ? <div className="note-grid">{notes.map((note) => <NoteCard key={note.id} note={note} catalog={catalog} />)}</div> : <div className="empty-state"><p>Notes not available for the selected semester and branch.</p><button className="button button-plain" type="button" onClick={onClear}>Clear filters</button></div>;
}

export default function NotesList() {
  const [searchParams, setSearchParams] = useSearchParams();
  const query = searchParams.toString();
  const [catalog, setCatalog] = useState({ subjects: [], semesters: [], branches: [] });
  const [availableNotes, setAvailableNotes] = useState([]);
  const selectedModule = searchParams.get("module") || "";
  const [modules, setModules] = useState([]);
  const [moduleLoading, setModuleLoading] = useState(false);
  const [moduleError, setModuleError] = useState("");
  useEffect(() => {
    getCatalog().then(({ data }) => setCatalog(data)).catch(() => {});
    getNotes().then(({ data }) => setAvailableNotes(Array.isArray(data) ? data : [])).catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    setModuleLoading(true); setModuleError("");
    getModules().then(({ data }) => { if (active) setModules(data); }).catch((error) => { if (active) setModuleError(getErrorMessage(error, "Unable to load modules.")); }).finally(() => { if (active) setModuleLoading(false); });
    return () => { active = false; };
  }, []);

  const apply = (values) => setSearchParams(Object.fromEntries(Object.entries(values).filter(([, value]) => value)));
  const clear = () => setSearchParams({});
  const initial = Object.fromEntries(new URLSearchParams(query));

  return <>
    <Navbar />
    <main className="notes-layout"><div className="page-wrap">
      <span className="eyebrow">Find your next useful resource</span>
      <div className="section-heading"><div><h1 style={{fontSize:"clamp(32px,5vw,45px)",margin:"0 0 8px",letterSpacing:"-1.5px"}}>Explore notes</h1><p className="muted" style={{margin:0}}>Browse approved notes shared by students across VTU.</p></div></div>
      <NotesFilters initial={initial} catalog={catalog} availableNotes={availableNotes} onApply={apply} onClear={clear} />
      <section className="subject-modules">
        {moduleLoading ? <p className="muted">Loading modules…</p> : moduleError ? <div className="message error">{moduleError}</div> : modules.length ? <div className="field subject-picker"><label htmlFor="module-browse">Browse notes by module</label><select id="module-browse" className="filter-control" value={selectedModule} onChange={(event) => setSearchParams(event.target.value ? { module: event.target.value } : {})}><option value="">Choose a module</option>{modules.filter((module) => module.module_number >= 1 && module.module_number <= 5).map((module) => <option key={module.id} value={module.id}>Module {module.module_number}</option>)}</select></div> : <p className="empty-state">No modules have been added yet.</p>}
      </section>
      <NotesResults query={query} catalog={catalog} onClear={clear} />
    </div></main>
  </>;
}
