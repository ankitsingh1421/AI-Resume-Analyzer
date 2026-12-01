import { useRef, useState } from "react";

const API = "http://localhost:8000";

function ScoreDial({ value }) {
  const r = 54, c = 2 * Math.PI * r;
  const tone = value >= 70 ? "good" : value >= 40 ? "mid" : "low";
  return (
    <div className={`dial ${tone}`} role="img" aria-label={`Overall match ${value} percent`}>
      <svg viewBox="0 0 140 140">
        <circle cx="70" cy="70" r={r} className="track" />
        <circle cx="70" cy="70" r={r} className="arc"
          strokeDasharray={c} strokeDashoffset={c - (c * value) / 100}
          transform="rotate(-90 70 70)" />
      </svg>
      <div className="dial-text"><strong>{value}%</strong><span>match</span></div>
    </div>
  );
}

function Bar({ label, value }) {
  return (
    <div className="bar">
      <div className="bar-head"><span>{label}</span><b>{value}%</b></div>
      <div className="bar-track"><i style={{ width: `${value}%` }} /></div>
    </div>
  );
}

function Chips({ items, kind, empty }) {
  if (!items?.length) return <p className="muted">{empty}</p>;
  return (
    <ul className="chips">
      {items.map((s) => <li key={s} className={kind}>{s}</li>)}
    </ul>
  );
}

function Field({ label, value }) {
  return (
    <div className="field">
      <dt>{label}</dt>
      <dd>{value || <span className="muted">Not found</span>}</dd>
    </div>
  );
}

export default function App() {
  const [file, setFile] = useState(null);
  const [jd, setJd] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [drag, setDrag] = useState(false);
  const input = useRef();

  const pick = (f) => {
    if (!f) return;
    if (!/\.(pdf|txt)$/i.test(f.name)) return setError("Choose a PDF or TXT file.");
    setError("");
    setFile(f);
  };

  const analyze = async () => {
    setError("");
    if (!file) return setError("Upload a resume first.");
    if (jd.trim().length < 20) return setError("Paste the job description (at least a few lines).");
    setLoading(true);
    try {
      const body = new FormData();
      body.append("resume", file);
      body.append("job_description", jd);
      const res = await fetch(`${API}/analyze`, { method: "POST", body });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Analysis failed.");
      setResult(data);
    } catch (e) {
      setError(e.message === "Failed to fetch"
        ? "Can't reach the API. Start the backend on port 8000." : e.message);
    } finally {
      setLoading(false);
    }
  };

  const reset = () => { setResult(null); setFile(null); setJd(""); setError(""); };
  const p = result?.profile, m = result?.match;
  const grouped = p?.skills.reduce((acc, s) => {
    (acc[s.category] ||= []).push(s.name);
    return acc;
  }, {});

  return (
    <div className="app">
      <header className="top">
        <h1>Resume Intelligence</h1>
        <p>See how a resume lines up with a job description, and which skills are missing.</p>
      </header>

      <main className="layout">
        <section className="panel inputs" aria-label="Inputs">
          <div
            className={`drop ${drag ? "over" : ""} ${file ? "has" : ""}`}
            onClick={() => input.current.click()}
            onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current.click()}
            onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]); }}
            tabIndex={0} role="button"
          >
            <input ref={input} type="file" accept=".pdf,.txt" hidden
              onChange={(e) => pick(e.target.files[0])} />
            {file ? (
              <><strong>{file.name}</strong><span>{(file.size / 1024).toFixed(0)} KB · click to replace</span></>
            ) : (
              <><strong>Drop a resume here</strong><span>PDF or TXT, or click to browse</span></>
            )}
          </div>

          <label htmlFor="jd" className="lbl">Job description</label>
          <textarea id="jd" rows={12} value={jd} onChange={(e) => setJd(e.target.value)}
            placeholder="Paste the full job posting: responsibilities, requirements, tools…" />

          {error && <p className="error" role="alert">{error}</p>}

          <div className="actions">
            <button className="primary" onClick={analyze} disabled={loading}>
              {loading ? "Analyzing…" : "Analyze resume"}
            </button>
            {(result || file || jd) && <button className="ghost" onClick={reset}>Clear</button>}
          </div>
        </section>

        <section className="panel results" aria-live="polite">
          {!result ? (
            <div className="empty">
              <h2>Your report will appear here</h2>
              <p>Add a resume and a job description, then select Analyze resume.</p>
              <p className="legend">
                <span className="chip match">Matched</span>
                <span className="chip miss">Missing</span>
                <span className="chip extra">Extra</span>
              </p>
            </div>
          ) : (
            <>
              <div className="summary">
                <ScoreDial value={m.overall_score} />
                <div className="bars">
                  <Bar label="Skills match" value={m.skill_score} />
                  <Bar label="Keyword match" value={m.keyword_score} />
                  <p className="muted">
                    {m.matched_skills.length} of {m.matched_skills.length + m.missing_skills.length} required skills found.
                  </p>
                </div>
              </div>

              <h3>Skills in the job description</h3>
              <p className="sub">Matched</p>
              <Chips items={m.matched_skills} kind="match" empty="No required skills matched." />
              <p className="sub">Missing from resume</p>
              <Chips items={m.missing_skills} kind="miss" empty="Nothing missing. Every required skill is covered." />
              {m.extra_skills.length > 0 && (<>
                <p className="sub">On the resume, not requested</p>
                <Chips items={m.extra_skills} kind="extra" />
              </>)}

              <h3>Missing keywords</h3>
              <Chips items={m.keywords_missing} kind="miss" empty="All top keywords appear in the resume." />

              <h3>Extracted profile</h3>
              <dl className="fields">
                <Field label="Name" value={p.name} />
                <Field label="Email" value={p.email} />
                <Field label="Phone" value={p.phone} />
                <Field label="Experience" value={p.experience_years && `${p.experience_years}+ years`} />
                <Field label="Education" value={p.education.join(", ")} />
                <Field label="Organizations" value={p.organizations.join(", ")} />
              </dl>

              <h3>All skills found</h3>
              {Object.keys(grouped).length ? Object.entries(grouped).map(([cat, items]) => (
                <div key={cat}><p className="sub">{cat}</p><Chips items={items} kind="plain" /></div>
              )) : <p className="muted">No known skills detected.</p>}
            </>
          )}
        </section>
      </main>
    </div>
  );
}
