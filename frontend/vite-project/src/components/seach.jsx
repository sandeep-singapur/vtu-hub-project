import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { searchNotes } from "../service/noteService";


function SearchCard() {
    const [searchParams, setSearchParams] = useSearchParams();
    const query = searchParams.get("search")?.trim() || "";
    const [search, setSearch] = useState(query);
    const [notes, setNotes] = useState([]);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (!query) {
            return;
        }

        let active = true;
        const loadSearchResults = async () => {
            setLoading(true);
            setError("");
            try {
                const response = await searchNotes({ search: query });
                if (active) {
                    setNotes(Array.isArray(response.data)
                        ? response.data
                        : response.data.results || []);
                }
            } catch (err) {
                console.error("Failed to fetch notes:", err);
                if (active) {
                    setError("Unable to search notes.");
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        };

        loadSearchResults();
        return () => {
            active = false;
        };
    }, [query]);

    const handleSearch = (event) => {
        event.preventDefault();
        const term = search.trim();
        setSearchParams(term ? { search: term } : {});
    };

    if (loading) {
        return <p className="notes-message">Loading notes...</p>;
    }

    if (query && error) {
        return <p className="notes-message error-message">{error}</p>;
    }

    return (
        <>
            <form className="notes-search-form" onSubmit={handleSearch} role="search">
                <input
                    type="search"
                    aria-label="Search notes"
                    placeholder="Search notes by title, subject, description or code..."
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                />
                <button type="submit">Search</button>
            </form>
            <div className="notes-grid">
                {!query ? (
                    <p>Enter a search term to find notes.</p>
                ) : notes.length === 0 ? (
                    <p>No notes found.</p>
                ) : (
                    notes.map((note) => (
                        <div className="note-card" key={note.id}>
                            <h3>{note.title}</h3>
                            <p>{note.subject_name}</p>
                            <p>{note.description}</p>
                            <Link
                                to={`/notes/${note.id}/open/`}
                                className="note-preview-btn"
                            >
                                Preview
                            </Link>
                        </div>
                    ))
                )}
            </div>
        </>
    );
}

export default SearchCard;
