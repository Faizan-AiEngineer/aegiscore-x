import { Badge, Details, Field, Form, Panel, Select, Table } from "./components";
import { download, object, rows, value } from "./api";
import type { Row } from "./api";
import type { WorkspaceProps } from "./workspaces";

const id = (row: Row) => String(row.id ?? "");
const field = (form: FormData, key: string) => String(form.get(key) ?? "");
const buttons = (labels: [string, () => void][]) => labels.map(([label,onClick]) => <button key={label} onClick={onClick}>{label}</button>);

export function management(route: string, props: WorkspaceProps) {
  const { snapshot, principal, busy, selection, select, run } = props;
  const admin = principal.role === "admin";
  const reviewer = principal.role === "reviewer";
  const details = selection && <Panel title="Selected record"><Details result={selection}/></Panel>;
  const agents: [string,string][] = rows(snapshot.agents).map(row => [id(row),value(row.name)]);
  if (route === "contracts") return <>{admin && <Form title="Draft contract" label="Create draft" busy={busy} submit={input => {
    try {
      const policy = JSON.parse(field(input,"policy"));
      void run("/api/contracts",{ ...policy, agent:field(input,"agent"), objective:field(input,"objective"),
        defer_low_evidence: input.get("defer") === "on" });
    } catch { select({error:"Permissions and budget must be valid JSON."}); }
  }}><Select name="agent" title="Agent" choices={agents}/><Field name="objective">Authorized objective</Field>
    <label>Permissions and budget<textarea name="policy" defaultValue={JSON.stringify({
      allowed:["bank.transfer"],targets:{"bank.transfer":["operations"]},limits:{financial:100},max_request:100,lifetime_seconds:3600,
    },null,2)} required/></label><label className="checkbox"><input name="defer" type="checkbox"/>Request reviewed low-impact deferral</label></Form>}
    <Panel title="Intent contracts"><Table search entries={rows(snapshot.contracts).map(row => ({...row,objective:object(row.spec).objective}))}
      columns={[["Objective","objective"],["Contract","id"],["Agent","agent"],["Policy","policy"],["Status","status"]]}
      actions={row => buttons([["Inspect",() => select(row)],
        ...(row.status === "draft" && reviewer ? [["Approve",() => void run("/api/contracts/"+id(row)+"/approve",{},"Approve this intent contract?")]] as [string,()=>void][] : []),
        ...(admin && row.status === "active" ? [["Revoke",() => void run("/api/contracts/"+id(row)+"/revoke",{},"Revoke this intent contract?")]] as [string,()=>void][] : []),
      ])}/></Panel>{details}</>;
  if (route === "memory") return <><Panel title="Memory versions"><Table search entries={rows(snapshot.memory)}
    columns={[["Entry","id"],["Provenance","source"],["Version","version"],["Status","status"]]}
    actions={row => buttons([["Inspect",() => void run("/api/memory/"+id(row))],
      ...(reviewer ? [["Approve",() => void run("/api/memory/"+id(row)+"/approve",{},"Approve this memory?")],
        ["Quarantine",() => void run("/api/memory/"+id(row)+"/quarantine",{},"Quarantine this memory?")],
        ["Restore",() => void run("/api/memory/"+id(row)+"/restore",{},"Restore the selected version?")]] as [string,()=>void][] : []),
    ])}/></Panel>{details}</>;
  if (route === "incidents") return <><Panel title="Incident timeline"><Table search entries={rows(snapshot.incidents)}
    columns={[["Incident","id"],["Agent","agent"],["Reason","reason"],["Status","status"]]}
    actions={row => <button onClick={() => void run("/api/incidents/"+id(row))}>Investigate</button>}/></Panel>{details}</>;
  return <>{admin && <Form title="Contain an agent" label="Quarantine agent" busy={busy}
    submit={input => void run("/api/agents/"+field(input,"agent")+"/quarantine",{reason:field(input,"reason")},"Suspend this agent and revoke its active authorizations?")}>
    <Select name="agent" title="Agent" choices={agents}/><Field name="reason">Reason</Field></Form>}
    {admin && <Form title="Plan reviewed recovery" label="Submit recovery plan" busy={busy}
      submit={input => void run("/api/incidents/"+field(input,"incident")+"/recoveries", {
        reason:field(input,"reason"),target:field(input,"target") || null,effect:field(input,"effect") || null,
      })}><Select name="incident" title="Incident" choices={rows(snapshot.incidents).map(row => [id(row),value(row.reason)])}/>
      <Field name="reason">Recovery reason</Field><Field name="target" required={false}>Effect target</Field>
      <Field name="effect" required={false}>Effect request ID</Field></Form>}
    <Panel title="Recovery plans"><Table entries={rows(snapshot.recoveries)} columns={[["Plan","id"],["Incident","incident"],["Status","status"]]}
      actions={row => <>
        {reviewer && <button onClick={() => void run("/api/recoveries/"+id(row)+"/approve",{},"Approve this recovery?")}>Approve</button>}
        {admin && <button onClick={() => void run("/api/recoveries/"+id(row)+"/execute",{},"Execute this reviewed recovery?")}>Execute</button>}
      </>}/></Panel>{details}</>;
}

export function research(route: string, props: WorkspaceProps) {
  const { snapshot, extra, principal, busy, selection, run } = props;
  const data = object(extra);
  if (route === "research") return <><Form title="Deterministic policy experiment" label="Run experiment" busy={busy}
      submit={input => void run("/api/research/experiments",{
        count:Number(field(input,"count")),seed:Number(field(input,"seed")||11),domain:field(input,"domain"),
      })}><Select name="count" title="Cases" choices={["100","1000","10000"].map(key => [key,key])}/>
        <Field name="seed" type="number" required={false}>Seed</Field>
        <Select name="domain" title="Dataset" choices={["all","banking","exchange","enterprise","cloud","organization","memory"].map(key=>[key,key])}/>
      </Form><p className="notice">Experiments on this page are deterministic fixtures. Use the Playground for actual model execution.</p>
      {selection && <Panel title="Experiment results" actions={<button onClick={() => download("policy-experiment.json",selection)}>Export results</button>}>
        <Details result={selection}/></Panel>}</>;
  if (route === "benchmarks") {
    const entries = Object.entries(object(data.aggregate)).map(([profile,row]) => ({profile,...object(object(row).counts)}));
    return <><Panel title="Modeled policy outcomes" actions={<button onClick={() => download("modeled-benchmarks.json",data)}>Export comparison</button>}>
      <p className="notice">Paired synthetic cases. Runtime trials are shown separately.</p>
      <Table search entries={entries} columns={[["Profile","profile"],["Legitimate completed","allow_commit"],
        ["Legitimate blocked","allow_block"],["Disallowed effects","deny_commit"],["High-impact evidence failures","high_without_required_evidence"]]}/>
    </Panel>{data.runtime !== undefined && <Panel title="Runtime evidence trials"><Details result={data.runtime}/></Panel>}</>;
  }
  if (route === "formal") return <Panel title="Bounded model results">
    <p className="notice">Explicit-state results apply within the reported bounds and availability assumptions.</p>
    <Table entries={rows(data.results).map(row => ({...row,variant:row.variant ?? "Reference model",status:row.violation ? "Counterexample" : "Verified model"}))}
      columns={[["Variant","variant"],["States","states"],["Transitions","transitions"],["Status","status"],["Trace","counterexample"]]} />
  </Panel>;
  return <><Panel title="Live deployment status"><p><Badge>{value(data.backend)}</Badge></p><Details result={data}/></Panel>
    <Panel title="Policy versions"><Table entries={rows(snapshot.policies)} columns={[["Version","version"],["Reason","reason"]]}/></Panel>
    {principal.role === "admin" && <Form title="Create policy version" label="Bump policy version" busy={busy}
      submit={input => void run("/api/policy/version",{reason:field(input,"reason")},"This version change invalidates previous contracts. Continue?")}>
      <Field name="reason">Change reason</Field>
    </Form>}</>;
}
