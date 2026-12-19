import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import Seo from "../components/Seo";
import { getErrorMessage } from "../service/api";
import { downloadNote, getCatalog, getNote, openNote } from "../service/noteService";

export default function NoteDetails() {
  const { id } = useParams();
  const [note, setNote] = useState(null); const [catalog, setCatalog] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(""); const [loading, setLoading] = useState(true);
  const [error, setError] = useState(""); const [downloadError, setDownloadError] = useState("");
  const [downloading, setDownloading] = useState(false);
  const isPdf = note?.file?.toLowerCase().endsWith(".pdf");

  useEffect(() => {
    let active = true; let objectUrl = "";
    const load = async () => {
      try {
        const [noteResponse, catalogResponse] = await Promise.all([getNote(id), getCatalog()]);
        if (!active) return;
        setNote(noteResponse.data); setCatalog(catalogResponse.data);
        if (noteResponse.data.file?.toLowerCase().endsWith(".pdf")) {
          const { data } = await openNote(id);
          if (active) {
            objectUrl = URL.createObjectURL(data); setPreviewUrl(objectUrl);
            const refreshedNote = await getNote(id);
            if (active) setNote(refreshedNote.data);
          }
        }
      } catch (requestError) {
        if (active) setError(getErrorMessage(requestError, "Unable to open this note."));
      } finally { if (active) setLoading(false); }
    };
    load();
    return () => { active = false; if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [id]);

  const download = async () => {
    setDownloading(true); setDownloadError("");
    try {
      const { data } = await downloadNote(id);
      const url = URL.createObjectURL(data); const anchor = document.createElement("a");
      anchor.href = url; anchor.download = note.file?.split("/").pop() || `${note.title}.pdf`;
      document.body.appendChild(anchor); anchor.click(); anchor.remove(); URL.revokeObjectURL(url);
    } catch (requestError) { setDownloadError(getErrorMessage(requestError, "Unable to download this file.")); }
    finally { setDownloading(false); }
  };

  const subject = note && (note.subject_name || catalog?.subjects?.find((item) => item.id === note.subject)?.subject_code || "Study material");
  const semester = catalog?.semesters?.find((item) => item.id === note?.semseter)?.number;
  const branch = catalog?.branches?.find((item) => item.id === note?.branch_name)?.name;

  const pageTitle = note ? `${note.title} | VTU Hub` : "VTU Study Notes | VTU Hub";
  const pageDescription = note?.description || `View ${note?.title || "approved study notes"} shared on VTU Hub.`;

  return <><Seo title={pageTitle} description={pageDescription} path={`/notes/${id}`} noindex={Boolean(error)} /><Navbar /><main className="detail-layout"><div className="page-wrap">
    <Link to="/notes" className="muted" style={{fontSize:13}}>← Back to notes</Link>
    {loading ? <div className="empty-state" style={{marginTop:20}}>Opening note…</div> : error ? <div className="message error" style={{marginTop:20}}>{error}</div> : <div className="detail-grid" style={{marginTop:22}}>
      <section>{isPdf ? (previewUrl ? <iframe className="pdf-frame" title={`Preview: ${note.title}`} src={previewUrl} /> : <div className="empty-state">Loading PDF preview…</div>) : <div className="empty-state" style={{minHeight:280,display:"grid",placeContent:"center"}}><div><span className="file-badge" style={{margin:"0 auto 15px"}}>{note.file?.split(".").pop()?.toUpperCase()}</span><h2 style={{fontSize:20,color:"#e2e8f0"}}>Preview isn’t available for this file</h2><p>Download the document to view it on your device.</p></div></div>}</section>
      <aside className="panel detail-side"><span className="eyebrow">Shared study notes</span><h1>{note.title}</h1><p className="subject-line" style={{fontSize:14}}>{subject}</p><p className="muted" style={{lineHeight:1.65}}>{note.description || "No description was provided for this resource."}</p><div className="note-meta" style={{borderTop:"1px solid #263449",borderBottom:"1px solid #263449",padding:"15px 0"}}><span>Semester {semester || "—"}</span>{branch && <span>{branch}</span>}<span>{note.view_count || 0} views</span><span>{note.download_count || 0} downloads</span></div><div className="detail-actions"><button className="button button-primary" onClick={download} disabled={downloading}>{downloading ? "Preparing download…" : "Download notes ↓"}</button></div>{downloadError && <div className="message error">{downloadError}</div>}</aside>
    </div>}
  </div></main></>;
}
