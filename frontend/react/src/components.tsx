import { useId, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import type { Row } from "./api";
import { value } from "./api";

export function Badge({ children }: { children: ReactNode }) {
  const text = String(children);
  const severity = /blocked|revoked|invalid|quarant|unknown|escalated/i.test(text) ? "danger"
    : /pending|experimental|review|warning/i.test(text) ? "warning" : "normal";
  return <span className={"badge " + severity}>{children}</span>;
}

export function Panel({ title, children, actions }: { title: string; children: ReactNode; actions?: ReactNode }) {
  return <section className="panel"><header><h2>{title}</h2>{actions}</header>{children}</section>;
}

export function Table({ entries, columns, actions, search }: {
  entries: Row[]; columns: [string, string][]; actions?: (row: Row) => ReactNode; search?: boolean;
}) {
  const [query, setQuery] = useState("");
  const id = useId();
  const matching = !query ? entries : entries.filter(record =>
    columns.some(([, field]) => value(record[field]).toLowerCase().includes(query.toLowerCase())));
  return <>{search && <div className="filter"><label htmlFor={id}>Filter records</label>
    <input id={id} value={query} onChange={event => setQuery(event.target.value)} /></div>}
    {matching.length ? <div className="table-scroll"><table><thead><tr>
      {columns.map(([label, key]) => <th scope="col" key={key}>{label}</th>)}{actions && <th scope="col">Actions</th>}
    </tr></thead><tbody>{matching.map((record, index) => <tr key={String(record.id ?? record.token ?? index)}>
      {columns.map(([, key]) => <td key={key}>{key === "status" ? <Badge>{value(record[key])}</Badge> : value(record[key])}</td>)}
      {actions && <td><div className="actions">{actions(record)}</div></td>}
    </tr>)}</tbody></table></div> : <p className="dim">No records match.</p>}</>;
}

export function Form({ title, submit, children, label, busy }: {
  title: string; submit: (input: FormData) => void; children: ReactNode; label: string; busy?: boolean;
}) {
  function handle(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const credential = event.currentTarget.elements.namedItem("credential");
    if (credential instanceof HTMLInputElement) credential.value = "";
    submit(data);
  }
  return <Panel title={title}><form onSubmit={handle}><div className="fields">{children}</div>
    <button className="primary" disabled={busy}>{label}</button></form></Panel>;
}

export function Field({ name, children, type, required }: {
  name: string; children: ReactNode; type?: string; required?: boolean;
}) {
  return <label>{children}<input name={name} type={type ?? "text"} required={required ?? true} /></label>;
}

export function Select({ name, title, choices }: { name: string; title: string; choices: [string, string][] }) {
  return <label>{title}<select name={name} aria-label={title}>{choices.map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>;
}

export function Details({ result }: { result: unknown }) {
  return <pre className="details">{JSON.stringify(result, null, 2)}</pre>;
}

export function dateValue(input: unknown): string {
  return typeof input === "number" && input > 0 ? new Date(input * 1000).toLocaleString() : "—";
}
