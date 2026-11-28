import { useState, useEffect } from "react";

const api = async (path, opts = {}, token) => {
  const res = await fetch("/api" + path, {
    ...opts,
    headers: { ...(opts.headers || {}), ...(token ? { Authorization: "Bearer " + token } : {}) },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Something went wrong.");
  return data;
};

function Gauge({ value }) {
  const r = 70, c = 2 * Math.PI * r;
  const color = value >= 70 ? "#12805c" : value >= 40 ? "#2f4bff" : "#c2410c";
  return (
    <div className="score">
      <svg viewBox="0 0 170 170" role="img" aria-label={`Match score ${value} percent`}>
        <circle cx="85" cy="85" r={r} fill="none" stroke="#dde2ee" strokeWidth="14" />
        <circle cx="85" cy="85" r={r} fill="none" stroke={color} strokeWidth="14" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - value / 100)} transform="rotate(-90 85 85)" />
        <text x="85" y="95" textAnchor="middle" fontSize="34" fontWeight="700" fill="#14213d">{Math.round(value)}%</text>
      </svg>
      <div>Match score</div>
    </div>
  );
}

function Chips({ items, kind }) {
  if (!items.length) return <p>None</p>;
  return <div className="chips">{items.map((s) => <span key={s} className={"chip " + kind}>{s}</span>)}</div>;
}

function Auth({ onAuth }) {
  const [mode, setMode] = useState("login");
  const [f, setF] = useState({ name: "", email: "", password: "" });
  const [err, setErr] = useState("");
  const submit = async (e) => {
    e.preventDefault(); setErr("");
    try {
      const d = await api("/" + mode, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(f) });
      onAuth(d.token, d.name);
    } catch (x) { setErr(x.message); }
  };
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  return (
    <main><form className="card" onSubmit={submit} style={{ maxWidth: 420, margin: "0 auto", width: "100%" }}>
      <h2>{mode === "login" ? "Log in" : "Create account"}</h2>
      {mode === "register" && (<><label htmlFor="n">Name</label><input id="n" value={f.name} onChange={set("name")} required /></>)}
      <label htmlFor="e">Email</label><input id="e" type="email" value={f.email} onChange={set("email")} required />
      <label htmlFor="p">Password</label><input id="p" type="password" value={f.password} onChange={set("password")} required minLength={6} />
      {err && <div className="err">{err}</div>}
      <p><button type="submit">{mode === "login" ? "Log in" : "Create account"}</button>{" "}
        <button type="button" className="ghost" onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "New here? Register" : "Have an account? Log in"}</button></p>
    </form></main>
  );
}

function Result({ r, onDownload }) {
  const p = r.parsed;
  return (
    <>
      <section className="card grid">
        <Gauge value={r.score} />
        <div>
          <h3>Found in your resume</h3>
          <p>{p.name} {p.email && "· " + p.email} {p.phone && "· " + p.phone}</p>
          <p>Education: {p.education.join(", ") || "not detected"} | Experience: {p.experience_months ? p.experience_months + " months" : "not stated"} | {p.word_count} words</p>
          <h3>Other skills you have</h3><Chips items={r.extra_skills} kind="neutral" />
          <p><button onClick={() => onDownload(r.id)}>Download PDF report</button></p>
        </div>
      </section>
      <section className="card grid">
        <div><h3>Matched skills ({r.matched_skills.length}/{r.required_skills.length})</h3><Chips items={r.matched_skills} kind="ok" /></div>
        <div><h3>Missing skills</h3><Chips items={r.missing_skills} kind="bad" /></div>
      </section>
      {r.required_skills.length > 0 && (
        <section className="card"><h3>Skill coverage</h3>
          <div className="bar"><span style={{ width: (r.matched_skills.length / r.required_skills.length) * 100 + "%" }} /></div>
        </section>
      )}
      <section className="card grid">
        <div><h3>How to improve</h3><ul className="tips">{r.tips.map((t) => <li key={t}>{t}</li>)}</ul></div>
        <div><h3>Learn the missing skills</h3>
          {r.resources.length === 0 ? <p>No gaps found.</p> : (
            <ul className="tips">{r.resources.map((x) => (
              <li key={x.skill}>{x.skill}: <a href={x.video} target="_blank" rel="noreferrer">video course</a>, <a href={x.docs} target="_blank" rel="noreferrer">roadmap</a></li>))}</ul>)}
        </div>
      </section>
    </>
  );
}

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || "");
  const [name, setName] = useState(localStorage.getItem("name") || "");
  const [file, setFile] = useState(null);
  const [jd, setJd] = useState("");
  const [title, setTitle] = useState("");
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const logout = () => { localStorage.clear(); setToken(""); setResult(null); setHistory([]); };
  const loadHistory = () => api("/history", {}, token).then(setHistory).catch(() => {});
  useEffect(() => { if (token) loadHistory(); }, [token]);

  if (!token) return (<><header><h1>Resume Analyzer</h1></header>
    <Auth onAuth={(t, n) => { localStorage.setItem("token", t); localStorage.setItem("name", n); setToken(t); setName(n); }} /></>);

  const submit = async (e) => {
    e.preventDefault(); setErr(""); setBusy(true);
    const fd = new FormData();
    fd.append("resume", file); fd.append("job_description", jd); fd.append("job_title", title);
    try { setResult(await api("/analyze", { method: "POST", body: fd }, token)); loadHistory(); }
    catch (x) { setErr(x.message); if (x.message.includes("log in")) logout(); }
    finally { setBusy(false); }
  };
  const open = (id) => api("/history/" + id, {}, token).then(setResult);
  const download = async (id) => {
    try {
      const res = await fetch(`/api/history/${id}/report`, { headers: { Authorization: "Bearer " + token } });
      if (!res.ok) throw new Error("Could not create the report.");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await res.blob());
      a.download = `resume-report-${id}.pdf`; a.click(); URL.revokeObjectURL(a.href);
    } catch (x) { setErr(x.message); }
  };
  const del = (id) => api("/history/" + id, { method: "DELETE" }, token).then(loadHistory);

  return (
    <>
      <header><h1>Resume Analyzer</h1><span>{name} <button className="ghost" style={{ color: "#fff", borderColor: "#fff" }} onClick={logout}>Log out</button></span></header>
      <main>
        <form className="card" onSubmit={submit}>
          <h2>Check your resume against a job</h2>
          <div className="grid">
            <div>
              <label htmlFor="f">Resume (PDF, DOCX or TXT, max 5 MB)</label>
              <input id="f" type="file" accept=".pdf,.docx,.txt" onChange={(e) => setFile(e.target.files[0])} required />
              <label htmlFor="t">Job title</label>
              <input id="t" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Backend Developer Intern" />
            </div>
            <div><label htmlFor="j">Job description</label>
              <textarea id="j" value={jd} onChange={(e) => setJd(e.target.value)} required placeholder="Paste the job description here" /></div>
          </div>
          {err && <div className="err">{err}</div>}
          <p><button disabled={busy}>{busy ? "Analyzing..." : "Analyze resume"}</button></p>
        </form>

        {result && <Result r={result} onDownload={download} />}

        <section className="card"><h2>Past analyses</h2>
          {history.length === 0 && <p>Your analyses will appear here.</p>}
          {history.map((h) => (
            <div className="hist" key={h.id}>
              <span><b>{h.job_title}</b> · {h.filename} · {new Date(h.created_at).toLocaleDateString()}</span>
              <span>{Math.round(h.score)}% <button className="ghost" onClick={() => open(h.id)}>View</button> <button className="ghost" onClick={() => del(h.id)}>Delete</button></span>
            </div>))}
        </section>
      </main>
    </>
  );
}
