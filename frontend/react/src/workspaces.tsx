import { ReactFlow, Controls, Background } from "@xyflow/react";
import type { Node, Edge } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { Badge, Details, Field, Form, Panel, Select, Table, dateValue } from "./components";
import { download, object, rows, value } from "./api";
import type { Principal, Row } from "./api";
import { management, research } from "./workflows";

export type Screen = "command"|"agents"|"playground"|"contracts"|"budgets"|"delegation"|"memory"|"trust"|
  "evidence"|"availability"|"incidents"|"containment"|"research"|"benchmarks"|"formal"|"health";
type ScreenDef = { title: string; icon: string; description: string; path?: string };
export const screens: Record<Screen, ScreenDef> = {
  command: { title:"Security Command Center", icon:"◈", description:"Live decisions, incidents, resource use and evidence status." },
  agents: { title:"Agent Registry", icon:"◎", description:"Registered identities and their approved scopes." },
  playground: { title:"Live Agent Security Playground", icon:"△", description:"Run structured tool choices through the protected execution boundary.", path:"/api/playground/options" },
  contracts: { title:"Intent Contract Studio", icon:"▤", description:"Approve and revoke exact task permissions and evidence policy." },
  budgets: { title:"Cumulative Risk Monitor", icon:"▥", description:"Committed exposure, outstanding reservations and recent effects." },
  delegation: { title:"Delegation Graph", icon:"⑂", description:"Contract ancestry and inherited authority." },
  memory: { title:"CognitiveShield", icon:"◇", description:"Memory provenance, quarantine, versions and recovery." },
  trust: { title:"Trust Dependency Graph", icon:"⌘", description:"Authority ownership and shared failure dependencies.", path:"/api/trust" },
  evidence: { title:"Evidence Vault", icon:"▣", description:"Signed action receipts and ledger verification.", path:"/api/evidence" },
  availability: { title:"Evidence Availability Center", icon:"◴", description:"Active witness policy, pending exposure and reconciliation.", path:"/api/evidence/status" },
  incidents: { title:"Incident Investigation", icon:"⌕", description:"Inspect attested events and separate observed from unknown outcomes." },
  containment: { title:"Containment and Recovery", icon:"⛨", description:"Quarantine, independently review recovery, and validate replacement credentials." },
  research: { title:"Research Laboratory", icon:"≋", description:"Run seeded comparisons on the deterministic policy fixtures.", path:"/api/playground/options" },
  benchmarks: { title:"Benchmark Comparison", icon:"▦", description:"Compare modeled utility, security effects, and availability.", path:"/api/research/phase3" },
  formal: { title:"Formal Verification", icon:"◊", description:"State bounds, assumptions, and deliberately weakened variants.", path:"/api/research/formal" },
  health: { title:"System Health and Administration", icon:"⊡", description:"State backend, isolated-service health, and policy history.", path:"/api/health" },
};

export const groups: [string, Screen[]][] = [
  ["Operations", ["command", "agents", "playground", "contracts", "budgets", "delegation"]],
  ["Security", ["memory", "trust", "evidence", "availability", "incidents", "containment"]],
  ["Research and system", ["research", "benchmarks", "formal", "health"]],
];
export type WorkspaceProps = {
  snapshot: Row; extra: unknown; principal: Principal; busy: boolean;
  selection: Row | null; select: (input: Row | null) => void;
  run: (path: string, body?: unknown, confirm?: string) => Promise<Row | null>;
};
const id = (row: Row) => String(row.id ?? "");
const rowOptions = (input: unknown, name: string): [string,string][] => rows(input).map(row => [id(row),value(row[name] ?? row.id)]);
const field = (form: FormData, key: string) => String(form.get(key) ?? "");

function Graph({ nodes, edges, select }: { nodes: Node[]; edges: Edge[]; select: WorkspaceProps["select"] }) {
  return nodes.length ? <div className="graph"><ReactFlow nodes={nodes} edges={edges} fitView
    nodesDraggable={false} nodesConnectable={false} onNodeClick={(_event,node) => select({ node: node.id, ...node.data })}>
    <Background /><Controls showInteractive={false} /></ReactFlow></div> : <p className="dim">No graph relationships recorded.</p>;
}

function ExposureChart({ entries }: { entries: Row[] }) {
  return entries.length ? <div className="chart" aria-label="Shared exposure chart"><ResponsiveContainer width="100%" height="100%">
    <BarChart data={entries}><XAxis dataKey="dimension" stroke="#a0b6c6"/><YAxis stroke="#a0b6c6"/>
      <Tooltip wrapperClassName="chart-tooltip" /><Bar dataKey="committed" name="Committed" fill="#66ccd1" />
      <Bar dataKey="reserved" name="Reserved" fill="#d7ac6d" />
    </BarChart></ResponsiveContainer></div> : <p className="dim">Waiting for budget data.</p>;
}

export function workspace(route: Screen, props: WorkspaceProps) {
  const { snapshot, extra, principal, run, busy, selection, select } = props;
  const data = object(extra);
  const recent = rows(snapshot.events);
  const admin = principal.role === "admin";
  const details = selection && <Panel title="Selected record"><Details result={selection} /></Panel>;
  switch (route) {
    case "command": {
      const counts = object(snapshot.counts);
      return <><div className="cards">{[
        ["Active agents","active_agents"], ["Evaluated operations","evaluated"], ["Blocked decisions","blocked"],
        ["Open incidents","open_incidents"], ["Committed effects","effects"], ["Quarantined agents","quarantined_agents"],
        ["Workflow completion","workflow_completion"], ["Evidence integrity","integrity"],
      ].map(([label,key]) => <div className="card" key={key}><span>{label}</span><strong>{value(
        key === "integrity" ? (Object.hasOwn(object(snapshot.evidence),"valid") ? object(snapshot.evidence).valid ? "Verified" : "Check needed" : undefined)
          : key === "workflow_completion" && counts.workflows !== undefined ? String(counts.completed_workflows) + " / " + String(counts.workflows)
             : counts[key] ?? snapshot[key])}</strong></div>)}</div>
      <div className="split"><Panel title="Recent signed events"><Table entries={recent.slice(0,10)}
        columns={[["Event","kind"],["ID","id"]]} actions={row => <button onClick={() => select(row)}>Inspect</button>}/></Panel>
        <Panel title="Shared budget utilization"><ExposureChart entries={rows(snapshot.budgets)}/></Panel></div>{details}</>;
    }
    case "agents": return <>{admin && <Form title="Register an agent" label="Register agent" busy={busy}
      submit={input => void run("/api/agents", { name: field(input,"name") })}><Field name="name">Agent name</Field></Form>}
      <Panel title="Agent identities"><Table search entries={rows(snapshot.agents).map(row => ({
        ...row, exposure: object(snapshot.agent_exposure)[id(row)], model: object(object(snapshot.agent_activity)[id(row)]).model ??
        object(object(snapshot.agent_activity)[id(row)]).driver, execution: object(object(snapshot.agent_activity)[id(row)]).status, contracts: rows(snapshot.contracts).filter(c => c.agent === row.id).map(c => object(c.spec).objective).join(", "),
      }))} columns={[["Name","name"],["Agent ID","id"],["Status","status"],["Objectives","contracts"],["Model or driver","model"],["Execution","execution"],["Exposure","exposure"]]} /></Panel>{details}</>;
    case "playground": {
      const scenario = Object.entries(object(data.scenarios)).filter(([key]) => !["revocation","witness"].includes(key));
      return <>{admin ? <Form title="Configure workflow" label="Run workflow" busy={busy} submit={input => void run("/api/playground/run", {
        scenario: field(input,"scenario"), driver: field(input,"driver"), seed: Number(field(input,"seed") || 11),
        contract: field(input,"contract"), agent_credential: field(input,"credential"),
        delegate_agent: field(input,"delegate") || null,
      })}>
        <Select name="scenario" title="Scenario" choices={scenario.map(([key,row]) => [key,value(object(row).goal)])}/>
        <Select name="driver" title="Driver" choices={[["deterministic","Deterministic simulator"],...(data.model ? [["llm",value(data.model)] as [string,string]] : [])]}/>
        <Select name="contract" title="Approved contract" choices={rows(snapshot.contracts).filter(row => row.status === "active").map(row => [id(row),value(object(row.spec).objective)])}/>
        <Field name="credential" type="password">Agent credential</Field><Field name="seed" type="number" required={false}>Seed (optional)</Field>
        <Select name="delegate" title="Delegate (optional)" choices={[["","None"],...rowOptions(snapshot.agents,"name")]}/>
      </Form> : <p className="notice">Workflow launch requires the administrator role.</p>}
      {selection && <><Panel title="Workflow outcomes"><p><Badge>{selection.driver === "llm" ? "genuine LLM execution" : "deterministic simulator"}</Badge></p>
        <Table entries={rows(selection.tools).map(row => {
          const effect = object(row.effect);
          return { ...row, summary: effect.scope ? value(effect.scope) + " · " + value(effect.target) +
            " · " + value(effect.units) + " units" : null };
        })} columns={[["Tool","tool"],["Decision","status"],["Reason","reason"],["Protected effect","summary"]]}
          actions={row => <button type="button" onClick={() => download("tool-result.json",row)}>Export</button>} />
        <p className="dim">Model output tokens {value(selection.token_output)} · Unauthorized resource effects {value(selection.unauthorized_effects)}</p>
      </Panel>{admin && <Form title="Contain affected agent" label="Quarantine agent" busy={busy}
        submit={input => void run("/api/agents/" + field(input,"agent") + "/quarantine", { reason: field(input,"reason") }, "Quarantine this agent and revoke its credentials?")}>
        <Select name="agent" title="Agent" choices={rowOptions(snapshot.agents,"name")}/><Field name="reason">Containment reason</Field>
      </Form>}</>}</>;
    }
    case "budgets": return <><Panel title="Shared exposure"><ExposureChart entries={rows(snapshot.budgets)} />
      <Table entries={rows(snapshot.budgets)} columns={[["Dimension","dimension"],["Committed","committed"],["Reserved","reserved"],["Cap","limit"]]}/></Panel>
      <Panel title="Outstanding reservations"><Table search entries={rows(snapshot.reservations)} columns={[["Request","request_id"],["Agent","agent"],["Units","units"],["Expires","expires"]]}/></Panel>
      <Panel title="Recent resource effects"><Table entries={rows(snapshot.effects)} columns={[["Action","scope"],["Target","target"],["Units","units"],["Request","request_id"]]}/></Panel></>;
    case "delegation": {
      const records = rows(snapshot.contracts);
      const agents = Object.fromEntries(rows(snapshot.agents).map(row => [id(row),value(row.name)]));
      const nodes = records.map((row,index) => ({ id:id(row), position:{x:row.parent ? 340 : 20,y:index*66},
        data:{ label:agents[value(row.agent)] || value(row.agent),scope:object(row.spec).allowed,status:row.status } }));
      const edges = records.filter(row => row.parent).map(row => ({id:id(row),source:String(row.parent),target:id(row)}));
      return <><Panel title="Contract ancestry"><Graph nodes={nodes} edges={edges} select={select}/></Panel>{details}</>;
    }
    case "trust": {
      const dependencies = Object.entries(object(data.authorities));
      const domains = [...new Set(dependencies.flatMap(([,names]) => Array.isArray(names) ? names.map(String) : []))];
      const nodes = [...dependencies.map(([name],index) => ({id:name,position:{x:0,y:index*72},data:{label:name}})),
        ...domains.map((name,index) => ({id:name,position:{x:380,y:index*60},data:{label:name}}))];
      const edges = dependencies.flatMap(([authority,names]) => Array.isArray(names) ? names.map(name =>
        ({id:authority+"-"+name,source:authority,target:String(name)})) : []);
      return <><Panel title="Authority and infrastructure dependencies"><Graph nodes={nodes} edges={edges} select={select}/></Panel>
        <Panel title="Modeled compromise cuts"><Details result={data.minimal_assumed_sets ?? data}/></Panel>{details}</>;
    }
    case "evidence": return <><Panel title="Signed evidence chain" actions={<div className="actions">
      <button onClick={() => void run("/api/evidence/verify")}>Verify evidence</button>
      <button onClick={() => download("aegiscore-evidence.json",data)}>Export evidence</button></div>}>
      <Table search entries={rows(data.events).map(row => ({...object(row.body), ...row})).reverse()}
        columns={[["Sequence","sequence"],["Event","kind"],["Receipt","id"],["SHA-256","hash"]]}
        actions={row => <button onClick={() => select(row)}>Inspect receipt</button>}/></Panel>{details}</>;
    case "availability": return <><Panel title="Witness policy" actions={admin && <button onClick={() => void run("/api/evidence/reconcile",{})}>Reconcile pending receipts</button>}>
      <p><Badge>{value(data.mode)}</Badge> <Badge>{object(snapshot.evidence).valid ? "witness verified" : "witness unverified"}</Badge></p><p className="dim">Pending {value(data.pending)} · Exposure {value(data.units)} / {value(data.unit_limit)} · Restricted {value(data.restricted)}</p>
      <Table search entries={rows(data.receipts).map(row => ({...row,when:dateValue(row.deadline)}))}
        columns={[["Reservation","token"],["Status","status"],["Age seconds","age_seconds"],["Units","units"],["Deadline","when"],["Attempts","attempts"]]}
        actions={row => <button onClick={() => void run("/api/evidence/deferred/"+row.token)}>Inspect local receipt</button>}/>
    </Panel>{details}</>;
    case "contracts": case "memory": case "incidents": case "containment":
      return management(route,props);
    case "research": case "benchmarks": case "formal": case "health":
      return research(route,props);
  }
}
