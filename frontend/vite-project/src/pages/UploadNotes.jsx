import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import { getErrorMessage } from "../service/api";
import { getCatalog, getModules, uploadNote } from "../service/noteService";

export default function UploadNotes() {
  const [catalog, setCatalog] = useState({ subjects: [], semesters: [], branches: [] });
  const [form, setForm] = useState({ title: "", subject: "", subject_other: "", subject_name: "", semseter: "", branch_name: "", description: "" });
  const [file, setFile] = useState(null); const [error, setError] = useState(""); const [done, setDone] = useState(false);
  const [progress, setProgress] = useState(0); const [loading, setLoading] = useState(false);
  const [modules, setModules] = useState([]); const [modulesLoading, setModulesLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    getCatalog().then(({ data }) => setCatalog(data)).catch((requestError) => setError(getErrorMessage(requestError, "Unable to load subjects and branches.")));
    setModulesLoading(true);
    getModules().then(({ data }) => setModules(data)).catch((requestError) => setError(getErrorMessage(requestError, "Unable to load modules."))).finally(() => setModulesLoading(false));
  }, []);
  const change = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value, ...(name === "subject" ? { subject_other: "" } : {}) }));
  };

  const submit = async (event) => {
    event.preventDefault(); setError(""); setDone(false);
    if (!file) { setError("Choose a PDF, DOC, or DOCX file to upload."); return; }
    if (file.size > 10 * 1024 * 1024) { setError("The file must be 10 MB or smaller."); return; }
    const payload = new FormData();
    Object.entries(form).forEach(([key, value]) => {
      if (!value) return;
      if (key === "subject" && value === "other") return;
      if (["subject", "semseter", "branch_name"].includes(key) && !/^\d+$/.test(value)) return;
      payload.append(key, value);
    });
    payload.append("file", file);
    setLoading(true);
    try {
      await uploadNote(payload, (event) => { if (event.total) setProgress(Math.round((event.loaded * 100) / event.total)); });
      setDone(true); setProgress(100); setTimeout(() => navigate("/dashboard"), 1400);
    } catch (requestError) { setError(getErrorMessage(requestError, "Upload failed. Check the form and try again.")); }
    finally { setLoading(false); }
  };

  return <><Navbar /><main className="upload-layout"><div className="page-wrap" style={{maxWidth:850}}>
    <span className="eyebrow">Contribute to the library</span><h1 style={{fontSize:"clamp(32px,5vw,44px)",letterSpacing:"-1.5px",marginBottom:8}}>Upload your notes</h1><p className="muted" style={{marginBottom:26}}>Give your file a little context so other students can find it.</p>
    <section className="upload-card">
      {catalog.subjects.length === 0 && <div className="message" style={{marginBottom:18}}>No subjects are configured yet. Ask an administrator to add subjects before uploading.</div>}
      <form onSubmit={submit} className="upload-grid">
        <div className="field wide"><label htmlFor="title">Title</label><input id="title" name="title" placeholder="e.g. Module 3 — Operating Systems" value={form.title} onChange={change} required maxLength={200} /></div>
        <div className="field"><label htmlFor="subject">Subject code</label><select id="subject" name="subject" value={form.subject} onChange={change} required><option value="">Choose a subject</option>{catalog.subjects.map((item) => <option value={item.id} key={item.id}>{item.subject_code}</option>)}<option value="other">Other</option></select>{form.subject === "other" && <input aria-label="Other subject code" name="subject_other" placeholder="Enter subject code" value={form.subject_other} onChange={(event) => setForm((current) => ({ ...current, subject_other: event.target.value }))} required maxLength={150} />}</div>
        <div className="field"><label htmlFor="subject_name">Subject name <span className="muted">(optional)</span></label><input id="subject_name" name="subject_name" placeholder="e.g. Operating Systems" value={form.subject_name} onChange={change} maxLength={150} /></div>
        <div className="field"><label htmlFor="module">Module</label><select id="module" name="module" value={form.module || ""} onChange={change} disabled={modulesLoading} required><option value="">{modulesLoading ? "Loading modules…" : modules.length ? "Choose a module" : "Add modules in Django Admin"}</option>{modules.filter((item) => item.module_number >= 1 && item.module_number <= 5).map((item) => <option value={item.id} key={item.id}>Module {item.module_number}</option>)}</select></div>
        <div className="field"><label htmlFor="semseter">Semester</label><select id="semseter" name="semseter" value={form.semseter} onChange={change}><option value="">Choose a semester</option>{catalog.semesters.map((item) => <option value={item.id} key={item.id}>Semester {item.number}</option>)}</select></div>
        <div className="field"><label htmlFor="branch_name">Branch</label><select id="branch_name" name="branch_name" value={form.branch_name} onChange={change}><option value="">Choose a branch</option>{catalog.branches.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}</select></div>
        <div className="field wide"><label htmlFor="description">Description <span className="muted">(optional)</span></label><textarea id="description" name="description" placeholder="What does this file cover?" value={form.description} onChange={change} /></div>
        <div className="field wide"><label htmlFor="file">Notes file</label><div className="file-drop"><input id="file" type="file" accept=".pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={(event) => setFile(event.target.files?.[0] || null)} required /><p className="muted" style={{fontSize:12,margin:"10px 0 0"}}>PDF, DOC, or DOCX · up to 10 MB · PDF files can be previewed online.</p>{file && <p style={{fontSize:13,margin:"12px 0 0"}}>{file.name} · {(file.size / 1024 / 1024).toFixed(2)} MB</p>}</div></div>
        {loading && <div className="field wide"><div className="upload-progress"><span style={{width:`${progress}%`}} /></div><span className="muted" style={{fontSize:12}}>Uploading… {progress}%</span></div>}
        {error && <div className="message error wide" role="alert">{error}</div>}{done && <div className="message success wide" role="status">Upload received. Your notes are hidden until an admin approves them.</div>}
        <div className="wide" style={{display:"flex",alignItems:"center",justifyContent:"space-between",gap:16,flexWrap:"wrap"}}><span className="muted" style={{fontSize:12}}>Uploads remain private until reviewed by an admin.</span><button className="button button-primary" disabled={loading || catalog.subjects.length === 0}>{loading ? "Uploading…" : "Submit for review →"}</button></div>
      </form>
      {!sessionStorage.getItem("access") && <p className="auth-switch">Please <Link to="/login">log in</Link> to upload notes.</p>}
    </section>
  </div></main></>;
}
