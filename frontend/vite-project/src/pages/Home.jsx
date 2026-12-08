import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import NoteCard from "../components/Notecard";
import { getNotes, getPopularNotes } from "../service/noteService";
import { getErrorMessage } from "../service/api";

export default function Home() {
  const [search, setSearch] = useState("");
  const [notes, setNotes] = useState([]);
  const [popular, setPopular] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    Promise.allSettled([getNotes(), getPopularNotes()]).then(([latest, mostViewed]) => {
      if (latest.status === "fulfilled") setNotes(latest.value.data.slice(0, 3));
      else setError(getErrorMessage(latest.reason, "Unable to load notes."));
      if (mostViewed.status === "fulfilled") setPopular(mostViewed.value.data.notes || []);
      setLoading(false);
    });
  }, []);

  const submitSearch = (event) => {
    event.preventDefault();
    const term = search.trim();
    navigate(term ? `/notes?search=${encodeURIComponent(term)}` : "/notes");
  };

  return <>
    <Navbar />
    <main>
      <section className="home-hero">
        <span className="eyebrow">The student-powered notes library</span>
        <h1>Study smarter.<br /><span>Move forward.</span></h1>
        <p>Find clear, useful notes shared by VTU students. Search by subject, code, semester, or topic and get back to learning.</p>
        <form className="hero-search" onSubmit={submitSearch} role="search">
          <div className="search-box">
            <span aria-hidden="true">⌕</span>
            <input aria-label="Search notes" placeholder="Try a subject code, topic, or semester…" value={search} onChange={(event) => setSearch(event.target.value)} />
            <button className="button button-primary" type="submit">Search notes <span aria-hidden="true">→</span></button>
          </div>
        </form>
        <div className="hero-links"><Link to="/notes">Browse the library ↓</Link><Link to="/upload">Share your notes ↗</Link></div>
        <div className="home-stats"><div><strong>{notes.length || "—"}</strong>Recent resources</div><div><strong>{popular.length || "—"}</strong>Popular resources</div><div><strong>10 MB</strong>Upload limit</div></div>
      </section>

      <section className="page-wrap home-section">
        <div className="section-heading"><div><span className="eyebrow">Fresh from the community</span><h2>Recently uploaded</h2></div><Link className="button button-plain" to="/notes">Explore all notes →</Link></div>
        {loading ? <div className="empty-state">Loading approved notes…</div> : error ? <div className="message error">{error}</div> : notes.length ? <div className="note-grid">{notes.map((note) => <NoteCard key={note.id} note={note} />)}</div> : <div className="empty-state">No approved notes yet. Check back soon or share the first set.</div>}
      </section>

      {popular.length > 0 && <section className="page-wrap home-section" style={{paddingTop: 0}}>
        <div className="section-heading"><div><span className="eyebrow">Student favourites</span><h2>Popular notes</h2></div></div>
        <div className="note-grid">{popular.slice(0, 3).map((note) => <NoteCard key={note.id} note={note} />)}</div>
      </section>}

      <section className="page-wrap">
        <div className="cta-panel"><div><span className="eyebrow">Give back to your batch</span><h2>Have notes that helped you?</h2><p>Upload them for review and make the next study session easier for someone else.</p></div><Link className="button button-primary" to="/upload">Share your notes <span aria-hidden="true">→</span></Link></div>
      </section>
    </main>
  </>;
}
