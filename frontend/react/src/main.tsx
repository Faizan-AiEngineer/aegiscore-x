import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { request } from "./api";
import type { Principal, Row } from "./api";
import { Badge } from "./components";
import { workspace, screens, groups } from "./workspaces";
import type { Screen } from "./workspaces";
import "./style.css";

function current(): Screen {
  const name = window.location.hash.slice(1);
  return Object.hasOwn(screens, name) ? name as Screen : "command";
}

function App() {
  const [route, setRoute] = useState(current);
  const [key, setKey] = useState("");
  const [principal, setPrincipal] = useState<Principal | null>(null);
  const [snapshot, setSnapshot] = useState<Row>({});
  const [extra, setExtra] = useState<Row>({});
  const [selection, select] = useState<Row | null>(null);
  const [alert, setAlert] = useState("");
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    function choose() { setRoute(current()); select(null); setAlert(""); }
    window.addEventListener("hashchange", choose);
    return () => window.removeEventListener("hashchange", choose);
  }, []);

  useEffect(() => {
    if (!key || !principal || principal.role === "agent") return;
    let active = true;
    request<Row>(key, "/api/console").then(result => {
      if (active) setSnapshot(result);
    }).catch(error => { if (active) setAlert(error.message); });
    const path = screens[route].path;
    if (path) request<Row>(key, path).then(result => {
      if (active) setExtra({ [route]: result });
    }).catch(error => { if (active) setAlert(error.message); });
    return () => { active = false; };
  }, [key, principal, route, revision]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const credential = String(new FormData(event.currentTarget).get("key") || "");
    setBusy(true); setAlert("");
    try {
      const result = await request<Principal>(credential, "/api/session");
      setPrincipal(result); setKey(credential);
    } catch (failure) { setAlert((failure as Error).message); }
    finally { setBusy(false); }
  }

  function signOut() {
    setPrincipal(null); setKey(""); setSnapshot({}); setExtra({}); select(null); setAlert("");
  }

  async function run(path: string, body?: unknown, confirm?: string): Promise<Row | null> {
    if (confirm && !window.confirm(confirm)) return null;
    setBusy(true); setAlert("");
    try {
      const result = await request<Row>(key, path, body);
      select(result);
      if (body !== undefined) setRevision(prev => prev + 1);
      return result;
    } catch (failure) {
      setAlert((failure as Error).message);
      return null;
    } finally { setBusy(false); }
  }

  return <div className="shell">
    <a className="skip" href="#main-content" onClick={event => { event.preventDefault(); document.getElementById("main-content")?.focus(); }}>Skip to workspace</a>
    <aside className="rail"><a className="brand" href="#command"><span className="mark">◈</span><div>AegisCore <b>X</b><small>Security Operations</small></div></a>
      <nav aria-label="Workspaces">{groups.map(([section, links]) => <div className="nav-group" key={section}>
        <span>{section}</span>{links.map(screen => <a key={screen} href={"#" + screen} aria-current={route === screen ? "page" : undefined}>
          <span className="nav-icon" aria-hidden="true">{screens[screen].icon}</span>{screens[screen].title}
        </a>)}</div>)}</nav>
      <div className="rail-footer"><span className="signal" /> Loopback research profile</div>
    </aside>
    <div className="content">
      <header className="topbar"><span>Operations <b> / </b>{screens[route].title}</span><div>
        <Badge>local simulation</Badge>{principal && <button onClick={signOut}>{principal.role} · Sign out</button>}</div></header>
      <main id="main-content" tabIndex={-1}>
        <div className="heading"><div><h1>{screens[route].title}</h1><p>{screens[route].description}</p></div>
          {principal && <button onClick={() => setRevision(value => value + 1)}>Refresh</button>}</div>
        {alert && <p className="alert" role="alert">{alert}</p>}
        {!principal ? <form className="login panel" onSubmit={signIn}><h2>Workspace sign-in</h2>
          <label>Workspace credential<input name="key" type="password" autoComplete="off" required /></label>
          <button className="primary" disabled={busy}>Sign in</button></form>
          : principal.role === "agent" ? <p className="notice">Agent credentials use the protected API or the agent desk in the <a href="/">legacy console</a>.</p>
          : workspace(route, { snapshot, extra: extra[route], principal, run, busy, selection, select })}
      </main>
      <footer>AegisCore X <span>·</span> v0.3.0 research console</footer>
    </div>
  </div>;
}

createRoot(document.getElementById("root")!).render(<App />);
