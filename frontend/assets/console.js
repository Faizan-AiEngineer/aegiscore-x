"use strict";

const view = document.querySelector("#view");
const nav = document.querySelector("#navigation");
const dialog = document.querySelector("#dialog");
const session = document.querySelector("#session");
const toast = document.querySelector("#toast");
const screens = {
  command: ["Command Center", "◈", "Enforcement decisions, observed effects and control health"],
  agents: ["Agent Registry", "◎", "Identities, objectives and live authorization state"],
  contracts: ["Intent Contract Studio", "▤", "Draft, approve and revoke machine-enforceable contracts"],
  budgets: ["Cumulative Risk Monitor", "▥", "Organization exposure and outstanding reservations"],
  delegation: ["Delegation Graph", "⌘", "Inspect contract ancestry and scope attenuation"],
  memory: ["AI Memory Security", "▧", "Provenance, integrity, versions and approval state"],
  trust: ["Trust Dependency Graph", "⌗", "Authority dependencies and common failure domains"],
  evidence: ["Evidence Vault", "▣", "Signed events, checkpoints and chain of custody"],
  incidents: ["Incident Investigation", "⌕", "Timelines and findings tied to signed evidence"],
  recovery: ["Containment & Recovery", "⚿", "Revoke access, review plans and verify recovery"],
  research: ["Research Laboratory", "≋", "Evaluate declared controls on deterministic policy fixtures"],
  benchmarks: ["Benchmark Comparison", "▦", "Paired synthetic experiments with five independent seeds"],
  formal: ["Formal Verification", "◇", "Bounded safety checks and deliberately weakened controls"],
  policy: ["Policy Administration", "⛭", "Operator roles, policy versions and audit history"],
  health: ["System Health", "⊡", "Local dependencies, evidence health and operating limits"],
  api: ["API Documentation", "{}", "OpenAPI methods and typed operation examples"],
  operation: ["Agent Desk", "▶", "Authorize and execute an operation against a simulated resource"],
};
const sections = {
  OPERATIONS: ["command", "agents", "contracts", "budgets", "delegation"],
  SECURITY: ["memory", "trust", "evidence", "incidents", "recovery"],
  SYSTEM: ["research", "benchmarks", "formal", "policy", "health", "api"],
};
const paths = {trust: "/api/trust", evidence: "/api/evidence", health: "/api/health", api: "/openapi.json", benchmarks: "/api/research/phase2", formal: "/api/research/formal"};
const dimensions = ["financial", "data", "compute", "operations"];
const sources = ["agent_observation", "external_document", "tool_response", "retrieved_content", "human_instruction", "system_policy"];
const profiles = ["rbac", "per_request", "guardrails", "stateful", "multi_approval", "full", "without_budget", "without_delegation", "without_provenance", "without_dependencies"];
const scopes = ["bank.transfer", "exchange.withdraw", "database.read", "cloud.allocate", "files.write", "communications.send", "memory.ingest"];
let key = "", principal = null, state = {}, catalog = {}, extra = {};
let report = null, verified = null, authorization = null, outcome = null;
let incident = "", evidence = "", contract = "", refreshId = 0, noticeTimer, activeAction = false;
let unavailableDomains = new Set();

const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[char]);
const title = (value) => String(value).replaceAll("_", " ");
const number = (value) => value == null ? "—" : new Intl.NumberFormat().format(value);
const time = (value) => value ? new Date(value * 1000).toLocaleString() : "—";
const pre = (value) => "<pre>" + esc(JSON.stringify(value, null, 2)) + "</pre>";
const identifier = (id) => '<span class="mono id" title="' + esc(id) + '">' + esc(id ? id.slice(0, 12) : "—") + '</span>';
const tag = (label, kind = "") => '<span class="tag ' + kind + '">' + esc(title(label)) + '</span>';
const flag = (label) => tag(label, ["active", "valid", "confirmed", "executed", "recovered"].includes(label) ? "ok" :
  ["quarantined", "revoked", "blocked", "contradicted"].includes(label) ? "error" :
  ["contained", "pending", "approved", "unknown", "draft"].includes(label) ? "warn" : "");
const empty = (message) => '<p class="empty">' + esc(message) + '</p>';
const button = (label, action, id = "", kind = "") => '<button type="button" class="' + kind + '" data-action="' +
  action + '" data-id="' + esc(id) + '">' + esc(label) + '</button>';
const panel = (label, content, controls = "") => '<section class="panel"><div class="panelhead"><h2>' + esc(label) +
  '</h2>' + controls + '</div>' + content + '</section>';
const table = (headers, rows, message = "No records yet.") => rows.length ?
  '<div class="tablewrap"><table><thead><tr>' + headers.map((label) => "<th scope=\"col\">" + esc(label) + "</th>").join("") +
  "</tr></thead><tbody>" + rows.map((row) => "<tr>" + row.map((cell) => "<td>" + cell + "</td>").join("") + "</tr>").join("") +
  "</tbody></table></div>" : empty(message);
const select = (name, label, options, chosen = "") => '<label>' + esc(label) +
  '<select name="' + name + '" aria-label="' + esc(label) + '" required>' + options.map(([id, text]) => '<option value="' + esc(id) + '"' +
    (id === chosen ? ' selected' : '') + '>' + esc(text) + '</option>').join("") + '</select></label>';
const input = (name, label, attributes = "") => '<label>' + esc(label) + '<input name="' + name + '" ' + attributes + '></label>';
const textarea = (name, label, value = "") => '<label class="wide">' + esc(label) + '<textarea name="' + name + '">' +
  esc(value) + '</textarea></label>';
const kv = (entries) => '<div class="rows">' + entries.map(([label, value]) =>
  '<div class="row"><span class="muted">' + esc(label) + '</span><span>' + value + '</span></div>').join("") + "</div>";
const meter = (label, value, maximum, detail) => '<div><div class="barname"><span class="capital">' + esc(title(label)) +
  '</span><span>' + esc(detail) + '</span></div><progress aria-label="' + esc(title(label)) + '" value="' +
  value + '" max="' + Math.max(maximum, 1) + '"></progress></div>';
const role = (name) => principal?.role === name;
const options = (items) => items.map((x) => [x, title(x)]);
const ids = (items, formatter) => items.map((item) => [item.id, formatter(item)]);
const split = (value) => value.split(",").map((item) => item.trim()).filter(Boolean);
const agentOptions = () => ids(state.agents, (item) => item.name);
const agentName = (identity) => state.agents.find((item) => item.id === identity)?.name ?? identity;
const fields = (value) => '<div class="fields">' + value + "</div>";
const actionsBar = (value) => '<div class="actions">' + value + "</div>";

async function request(path, body, auth = key) {
  const headers = auth ? {Authorization: "Bearer " + auth} : {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch(path, {headers, method: body === undefined ? "GET" : "POST",
    body: body === undefined ? undefined : JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((item) => item.loc.slice(1).join(".") + " " + item.msg).join(" · ") : data.detail;
    throw new Error(detail || "Request failed with status " + response.status);
  }
  return data;
}

function notice(message, error = false) {
  clearTimeout(noticeTimer);
  toast.textContent = message;
  toast.classList.toggle("error", error);
  toast.hidden = false;
  noticeTimer = setTimeout(() => { toast.hidden = true; }, 6500);
}

function message(label, content) {
  dialog.innerHTML = "<h2>" + esc(label) + '</h2><div class="dialogtext">' + content + '</div>' + button("Close", "close");
  dialog.showModal();
}

function ask(label, content, submit) {
  dialog.innerHTML = "<h2>" + esc(label) + '</h2><form>' + content +
    actionsBar('<button class="primary" type="submit">' + esc(submit) + "</button>" + button("Cancel", "close")) + "</form>";
  dialog.showModal();
  return new Promise((resolve) => {
    dialog.querySelector("form").addEventListener("submit", (event) => {
      event.preventDefault();
      resolve(new FormData(event.target));
      dialog.close();
    });
    dialog.addEventListener("close", () => resolve(null), {once: true});
  });
}

const confirmAction = (label, text) => ask(label, "<p>" + esc(text) + "</p>", "Confirm");
function oneTimeCredential(label, result) {
  message(label, "<p>Save this credential for the agent. The API returns it once.</p><pre>" +
    esc(result.credential) + "</pre><p>Agent identifier " + esc(result.id || result.agent) + "</p>");
}
function download(name, value) {
  const source = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2)], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = source;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(source), 1000);
}

function route() {
  const name = location.hash.slice(1);
  if (role("agent")) return name === "api" ? name : "operation";
  return Object.hasOwn(screens, name) && name !== "operation" ? name : "command";
}
function renderNavigation(page) {
  const items = (list) => list.map((name) => '<a href="#' + name + '"' + (name === page ? ' aria-current="page"' : "") +
    '><span aria-hidden="true" class="icon">' + esc(screens[name][1]) + "</span>" + esc(screens[name][0]) + "</a>").join("");
  nav.innerHTML = role("agent") ? items(["operation", "api"]) : Object.entries(sections)
    .map(([label, list]) => '<span class="group">' + esc(label) + '</span>' + items(list)).join("");
  document.querySelector("#crumb").textContent = screens[page][0];
  session.textContent = principal ? title(principal.role) + " · Sign out" : "Sign in";
}
function render() {
  const page = route();
  renderNavigation(page);
  if (!principal && page !== "api") {
    view.innerHTML = '<section class="panel login"><span class="eyebrow">LOCAL WORKSPACE</span><h1>Operator sign-in</h1>' +
      '<p class="muted">Enter a credential from your local workspace access file.</p><form id="login">' +
      fields(input("credential", "Workspace credential", 'type="password" required autocomplete="off"')) +
      '<button class="primary" type="submit">Sign in</button></form></section>';
    return;
  }
  const [label, , description] = screens[page];
  view.innerHTML = '<div class="hero"><div><h1>' + esc(label) +
    '</h1><p class="subtitle">' + esc(description) + '</p></div>' +
    (principal ? button("Refresh", "refresh") : "") + '</div>' + views[page]();
}
async function refresh() {
  const token = ++refreshId;
  const page = route();
  if (!principal && page !== "api") { render(); return; }
  view.setAttribute("aria-busy", "true");
  try {
    const [snapshot, pageData, resources] = await Promise.all([
      principal && !role("agent") ? request("/api/console") : null,
      paths[page] ? request(paths[page]) : null,
      principal && !role("agent") && !Object.keys(catalog).length ? request("/api/catalog") : null,
    ]);
    if (token !== refreshId) return;
    if (snapshot) state = snapshot;
    if (resources) catalog = resources;
    extra[page] = pageData;
    if (page === "incidents") {
      incident ||= state.incidents[0]?.id || "";
      const findings = incident ? await request("/api/incidents/" + incident) : null;
      if (token !== refreshId) return;
      extra.incident = findings;
    }
    render();
  } catch (error) {
    if (token === refreshId) {
      if (error.message.includes("revoked credential")) signOut();
      else {
        view.innerHTML = panel("Workspace unavailable", empty(error.message), button("Retry", "refresh"));
        notice(error.message, true);
      }
    }
  } finally {
    if (token === refreshId) view.removeAttribute("aria-busy");
  }
}
function signOut() {
  ++refreshId;
  toast.hidden = true;
  key = "";
  principal = null;
  state = extra = catalog = {};
  report = authorization = outcome = verified = null;
  incident = evidence = contract = "";
  unavailableDomains = new Set();
  location.hash = "command";
  view.removeAttribute("aria-busy");
  render();
}

function budgetMeters() {
  return '<div class="barset">' + state.budgets.map(({dimension, committed, reserved, limit}) => meter(
    dimension, committed + reserved, limit, number(committed) + " committed · " + number(reserved) + " reserved / " + number(limit)
  )).join("") + "</div>";
}
function eventTable(events) {
  return table(["Time", "Event", "Agent or actor", "Evidence"], events.map((item) => [
    esc(time(item.at)), flag(item.kind), identifier(item.details.agent || item.details.actor), button("Inspect", "event", item.id),
  ]), "No signed evidence yet.");
}


const views = {
  command() {
    const counts = [
      ["Active agents", "active_agents"], ["Authorization records", "authorized"],
      ["Blocked decisions", "blocked"], ["Open incidents", "open_incidents"],
      ["Committed effects", "effects"], ["Quarantined agents", "quarantined_agents"],
      ["Recorded decisions", "evaluated"], ["Pending evidence", "outbox_pending"],
    ];
    const cards = '<section class="cards" aria-label="Security metrics">' + counts.map(([label, field]) =>
      '<article class="card"><div class="label">' + esc(label) + '</div><div class="value ' +
      (field === "blocked" ? "" : "ok") + '">' + number(state.counts[field] ?? state[field]) + '</div></article>').join("") + "</section>";
    return cards + '<div class="cols">' + panel("Recent activity", eventTable(state.events.slice(0, 8)),
      '<a href="#evidence">Open vault</a>') + '<div>' + panel("Shared exposure", budgetMeters()) +
      panel("Control health", kv([["Evidence integrity", flag(state.evidence.valid ? "valid" : "unknown")],
        ["Policy version", esc(state.policy)], ["Operating mode", tag("Local simulation", "ok")]])) + '</div></div>';
  },
  agents() {
    return panel("Registered agents", table(["Agent", "Identity", "Status", "Objectives", "Reservations", "Exposure"], state.agents.map((item) => [
      esc(item.name), identifier(item.id), flag(item.status),
      esc(state.contracts.filter((c) => c.agent === item.id && c.status === "active" &&
        c.policy === state.policy && c.expires > Date.now() / 1000).map((c) => c.spec.objective).join(" · ") || "—"),
      number(state.reservations.filter((r) => r.agent === item.id).length),
      esc(Object.entries(state.agent_exposure?.[item.id] || {}).map(([dimension, units]) => number(units) + " " + dimension).join(" · ") || "—"),
    ]), "Register an agent to create its identity."), role("admin") ? button("Register agent", "register", "", "primary") : "");
  },
  contracts() {
    return panel("Intent contracts", table(["Objective", "Agent", "Scope", "Policy", "Expires", "Status", "Actions"],
      state.contracts.map((item) => [
        esc(item.spec.objective), esc(agentName(item.agent)), esc(item.spec.allowed.join(", ")), esc(item.policy),
        esc(time(item.expires)), flag(item.status),
        button("Details", "contractDetail", item.id) +
          (role("reviewer") && item.status === "draft" ? button("Approve", "approveContract", item.id) : "") +
          (role("admin") && item.status !== "revoked" ? button("Revoke", "revokeContract", item.id, "danger") : ""),
      ]), "Create a contract for a registered agent."), role("admin") ? button("Draft contract", "draft", "", "primary") : "");
  },
  budgets() {
    return panel("Organization exposure", budgetMeters(), role("admin") ? button("Reconcile", "reconcile") : "") +
      panel("Live reservations", table(["Agent", "Request", "Contract", "Dimension", "Units", "Expires"], state.reservations.map((r) => [
        esc(agentName(r.agent)), esc(r.request_id), identifier(r.contract), esc(r.dimension), number(r.units), esc(time(r.expires)),
      ]))) + panel("Committed resource effects", table(["Agent", "Scope", "Target", "Units", "Recovery class"], state.effects.map((r) => [
        esc(agentName(r.agent)), esc(r.scope), esc(r.target), number(r.units), flag(r.reversibility),
      ])));
  },
  delegation() {
    const edges = state.contracts.filter((item) => item.parent);
    const graph = '<div class="graph">' + edges.map((item) => {
      const parent = state.contracts.find((c) => c.id === item.parent);
      return '<div class="graphline">' + button(parent ? agentName(parent.agent) : item.parent, "focusContract", item.parent, "node") +
        '<span class="edges" aria-label="delegates to">⟶</span>' +
        button(agentName(item.agent) + " · " + item.status, "focusContract", item.id, "node") + "</div>";
    }).join("") + "</div>";
    const chosen = state.contracts.find((item) => item.id === contract);
    return panel("Contract ancestry", edges.length ? graph : empty("Delegated contracts appear after an agent submits a child contract.")) +
      (chosen ? panel("Selected scope", kv([["Agent", esc(agentName(chosen.agent))], ["Objective", esc(chosen.spec.objective)],
        ["Parent", identifier(chosen.parent)], ["Status", flag(chosen.status)], ["Limits", esc(JSON.stringify(chosen.spec.limits))]])) : "");
  },
  memory() {
    return panel("Memory versions", table(["Entry", "Agent", "Source", "Namespace", "Parent", "Integrity", "State", "Actions"],
      state.memory.map((entry) => [
        identifier(entry.id), esc(agentName(entry.owner)), tag(entry.source), esc(entry.namespace), identifier(entry.parent),
        flag(entry.integrity ? "valid" : "contradicted"), flag(entry.status),
        button("Read", "readMemory", entry.id) +
         (!role("reviewer") ? "" : entry.status === "pending" ? button("Approve", "approveMemory", entry.id) +
          button("Quarantine", "quarantineMemory", entry.id) : entry.status === "active" ?
          button("Share", "shareMemory", entry.id) + button("Quarantine", "quarantineMemory", entry.id) :
          entry.status === "superseded" ? button("Restore", "restoreMemory", entry.id) : ""),
      ]), "The vault has no ingested observations."));
  },
  trust() {
    const data = extra.trust;
    const controls = Object.entries(data.authorities);
    const domains = [...new Set(controls.flatMap(([, dependencies]) => dependencies))].sort();
    const unavailable = controls.filter(([, dependencies]) => dependencies.some((d) => unavailableDomains.has(d)));
    const switches = '<fieldset><legend>Unavailable domains</legend>' + domains.map((domain) =>
      '<label><input type="checkbox" name="trust-fixture" value="' + esc(domain) + '"' +
      (unavailableDomains.has(domain) ? ' checked' : '') + '> ' + esc(domain) + '</label>').join("") + '</fieldset>';
    const simulation = panel("Simulated availability", switches + kv([
      ["Required proofs", tag(unavailable.length ? "Unavailable" : "Available", unavailable.length ? "error" : "ok")],
      ["Affected authorities", esc(unavailable.map(([name]) => name).join(", ") || "None")],
    ]));
    return '<div class="cols">' + panel("Authority dependency map", '<div class="graph">' +
      Object.entries(data.authorities).map(([name, dependencies]) => '<div class="graphline">' +
        button(title(name), "authority", name, "node") + '<span class="edges" aria-hidden="true">⟶</span><div class="checkline">' +
        dependencies.map((item) => button(item, "trustDomain", item, "node")).join("") + "</div></div>").join("") + "</div>") +
      panel("Minimal shared failure sets", table(["Assumed failed domains"], data.minimal_assumed_sets.map((items) => [
        items.map((item) => tag(item, item === "runtime-host" ? "warn" : "")).join(" "),
      ])) + '<p class="muted">' + esc(data.assumption) + '</p><p class="notice">All local authorities share one runtime host.</p>') + "</div>" + simulation;
  },
  evidence() {
    const checkpoint = extra.evidence.checkpoint.head;
    const events = extra.evidence.events.map((entry) => entry.body).reverse();
    const selected = extra.evidence.events.find((entry) => entry.body.id === evidence);
    return panel("Signed checkpoint", kv([["Chain sequence", number(checkpoint.sequence)], ["Head digest", identifier(checkpoint.hash)],
      ["Signing key", identifier(checkpoint.public_key)], ["Integrity", verified ? flag(verified.valid ? "valid" : "contradicted") : "Verify to inspect"]]),
      actionsBar(button("Verify evidence", "verify") + button("Export evidence", "exportEvidence"))) +
      (selected ? panel("Selected receipt", pre(selected)) : "") + panel("Chain of custody", eventTable(events));
  },
  incidents() {
    const current = extra.incident;
    const selector = state.incidents.length ? select("incident", "Incident", ids(state.incidents, (item) =>
      agentName(item.agent) + " · " + item.status + " · " + time(item.created)), incident) : empty("No incidents have been recorded.");
    return panel("Incident selection", selector) + (!current ? "" :
      panel("Evidence-based findings", table(["Classification", "Action", "Finding", "Evidence"], current.findings.map((finding) => [
        flag(finding.classification), esc(finding.request || "—"), esc(finding.finding),
        finding.evidence.map((id) => button("Inspect", "event", id)).join(" "),
      ]), "No correlated operation findings.")) + panel("Agent timeline", eventTable(current.timeline.slice().reverse())));
  },
  recovery() {
    const contain = role("admin") && state.agents.length ? button("Contain agent", "quarantine", "", "danger") : "";
    return panel("Containment status", table(["Incident", "Agent", "Reason", "State", "Actions"], state.incidents.map((item) => [
      identifier(item.id), esc(agentName(item.agent)), esc(item.reason), flag(item.status),
      (role("admin") && item.status === "contained" ? button("Plan recovery", "plan", item.id) : "") +
      button("Investigate", "investigate", item.id),
    ])), contain) + panel("Recovery approvals", table(["Plan", "Incident", "Reason", "State", "Actions"], state.recoveries.map((item) => [
      identifier(item.id), identifier(item.incident), esc(item.plan.reason), flag(item.status),
      role("reviewer") && item.status === "planned" ? button("Approve recovery", "approveRecovery", item.id) :
        role("admin") && item.status === "approved" ? button("Execute recovery", "executeRecovery", item.id) : "",
    ])));
  },
  research() {
    const form = '<form id="experiment">' + fields(select("count", "Operations", [100, 1000, 10000, 100000].map((x) => [String(x), number(x)])) +
      input("seed", "Seed", 'type="number" min="0" max="2147483647" value="11" required') +
      select("domain", "Laboratory", options(["all", "banking", "exchange", "enterprise", "cloud", "organization", "memory"]))) +
      '<fieldset><legend>Configurations</legend>' + profiles.map((x) => '<label><input name="profiles" type="checkbox" value="' +
      x + '" checked> ' + esc(title(x)) + '</label>').join("") + '</fieldset><button type="submit" class="primary">Run experiment</button></form>';
    if (!report) return panel("Experiment settings", form) + panel("Results", empty("Run an experiment to compare baseline and ablation decisions."));
    const results = Object.entries(report.results);
    const bars = '<div class="barset">' + results.map(([name, row]) => meter(name, row.unauthorized,
      row.unauthorized + row.prevented, number(row.unauthorized) + " / " + number(row.unauthorized + row.prevented))).join("") + "</div>";
    return panel("Experiment settings", form) +
      '<div class="cols">' + panel("Comparative results · seed " + report.seed, table(
        ["Profile", "Legitimate", "False blocks", "Unauthorized", "Prevented", "Decision p95"],
        results.map(([name, row]) => [esc(title(name)), number(row.authorized), number(row.false_blocks),
          number(row.unauthorized), number(row.prevented), number(row.decision_p95_us) + " μs"]),
      ), button("Export results", "exportResearch")) + panel("Unauthorized commits", bars) + "</div>" +
      panel("Scenario outcomes and intervals", pre(report.results.full || results[0][1]));
  },
  policy() {
    return '<div class="cols">' + panel("Operator roles", table(["Operator", "Role", "Status"], state.identities.map((item) =>
      [esc(item.name), tag(item.role), flag(item.status)]))) +
      panel("Policy versions", table(["Version", "Reason", "Created"], state.policies.map((item) =>
        [esc(item.version), esc(item.reason), esc(time(item.created))])),
      role("admin") ? button("Advance policy version", "version", "", "danger") : "") + '</div>' +
      panel("Policy audit", eventTable(state.events.filter((item) => item.kind.includes("policy") || item.kind.includes("contract"))));
  },
  benchmarks() {
    const data = extra.benchmarks;
    return panel("Modeled policy outcomes", '<p class="notice">' + number(data.seeds.length * data.cases_per_seed) +
      ' synthetic cases per profile · ' + number(data.seeds.length) + ' paired seeds</p>' +
      table(["Profile", "Legitimate completed", "Legitimate blocked", "Disallowed effects", "High-impact evidence failures"],
        Object.entries(data.aggregate).map(([name, item]) => [
          esc(title(name)), number(item.counts.allow_commit ?? 0), number(item.counts.allow_block ?? 0),
          number(item.counts.deny_commit ?? 0), number(item.counts.high_without_required_evidence ?? 0),
        ])));
  },
  formal() {
    const model = extra.formal;
    return panel("Bounded model results", '<p class="notice">Verified within the explicit-state model. Deployment assumptions require separate tests.</p>' +
      table(["Variant", "States", "Transitions", "Finding", "Shortest observed trace"],
        model.results.map((row) => [esc(row.variant || "Verified model"), number(row.states), number(row.transitions),
          flag(row.violation ? "contradicted" : "valid"), esc(row.counterexample?.join(" → ") || "—")])));
  },
  health() {
    const data = extra.health;
    return '<div class="cols">' + panel("Service status", kv([
      ["State store", tag(data.state_store, "ok")], ["Database backend", esc(title(data.backend))],
      ["Evidence store", tag(data.evidence_store, "ok")], ["Process profile", esc(data.mode)],
      ["Evidence integrity", flag(data.evidence_valid ? "valid" : "contradicted")],
      ["Required authority roles", number(data.authorities)], ["Pending evidence deliveries", number(state.outbox_pending)],
    ])) + '<div>' + panel("Enforcement boundaries", '<p class="notice">Loopback-only local simulation</p>' +
      '<p class="muted">Administrative and physical trust separation remain unverified. The deterministic agent uses typed tool requests. Model integration requires a configured local runtime.</p>') +
      (Object.keys(data.authority_health || {}).length ? panel("Isolated role processes", kv(Object.entries(data.authority_health)
        .map(([role, value]) => [title(role), flag(value === "reachable" ? "valid" : "unknown")]))) : "") + "</div></div>";
  },
  api() {
    return panel("HTTP API", '<p class="muted">Use the Authorization header with a bearer credential. Mutations enforce role and identity at the server.</p>' +
      table(["Method", "Endpoint", "Group"], Object.entries(extra.api.paths).flatMap(([path, operations]) =>
        Object.entries(operations).map(([method, operation]) => [tag(method.toUpperCase()), esc(path), esc(operation.tags?.join(", "))]))),
      '<a class="button" href="/openapi.json" target="_blank" rel="noopener">OpenAPI JSON</a>') +
      panel("Example operation", pre({id: "first-effect", contract: "contract-id", scope: "bank.transfer", target: "operations", units: 35}));
  },
  operation() {
    const previous = authorization?.payload.operation ?? {};
    return panel("Request", '<form id="operation">' + fields(
      input("contract", "Contract identifier", 'required maxlength="64" value="' + esc(previous.contract) + '"') +
      input("id", "Request identifier", 'maxlength="64" placeholder="Generated if blank" value="' + esc(previous.id) + '"') +
      select("scope", "Scope", options(scopes), previous.scope) +
      input("target", "Resource target", 'required maxlength="64" placeholder="operations" value="' + esc(previous.target) + '"') +
      input("units", "Units", 'required type="number" min="1" value="' + esc(previous.units ?? 1) + '"') +
      input("after", "Preceding request ID (optional)", 'maxlength="64" value="' + esc(previous.after) + '"') +
      select("source", "Memory source", options(sources), authorization?.payload.source) +
      input("parent", "Prior memory entry (optional)", 'maxlength="64" value="' + esc(authorization?.payload.parent) + '"') +
      textarea("content", "Memory content", authorization?.payload.content ?? "")
    ) + actionsBar('<button class="primary" type="submit">Authorize exact action</button>' +
      (authorization?.token ? button("Execute authorized action", "execute") : "")) + "</form>") +
      (outcome ? panel("Resource response", pre(outcome)) : "");
  },
};


async function mutation(path, body = {}) {
  const result = await request(path, body);
  await refresh();
  return result;
}

const actions = {
  close: () => dialog.close(),
  refresh,
  async register() {
    const data = await ask("Register agent", fields(input("name", "Agent name", 'required maxlength="100"')), "Register");
    if (!data) return;
    oneTimeCredential("Agent registered", await mutation("/api/agents", {name: data.get("name")}));
  },
  async draft() {
    if (!state.agents.length) { notice("Register an agent before drafting a contract.", true); return; }
    const data = await ask("Draft intent contract", fields(
      select("agent", "Agent", agentOptions()) + input("objective", "Objective", 'required maxlength="100"') +
      input("max_request", "Maximum units per request", 'required type="number" min="1" value="100"') +
      input("lifetime_seconds", "Lifetime in seconds", 'required type="number" min="1" max="86400" value="3600"') +
      dimensions.map((x) => input(x, title(x) + " limit", 'required type="number" min="0" value="' +
        (x === "financial" ? 100 : 0) + '"')).join("") +
      textarea("scopes", "Scope and target(s), one scope per line", "bank.transfer: operations") +
      input("prohibited", "Prohibited scopes (comma separated)") + input("approvals", "Approval scopes (comma separated)") +
      '<label>Permit delegation<input name="delegation" type="checkbox"></label>'
    ) + '<details><summary>Show available resource targets</summary>' + pre(Object.fromEntries(
      Object.entries(catalog).map(([scope, detail]) => [scope, detail.targets]))) + '</details>', "Create draft");
    if (!data) return;
    const pairs = data.get("scopes").trim().split("\n").filter((line) => line.trim()).map((line) => line.split(":"));
    if (pairs.some((pair) => pair.length !== 2)) throw new Error("Each scope line needs one colon between scope and targets.");
    const targets = Object.fromEntries(pairs.map(([scope, list]) => [scope.trim(), split(list)]));
    await mutation("/api/contracts", {
      agent: data.get("agent"), objective: data.get("objective"), allowed: Object.keys(targets), targets,
      prohibited: split(data.get("prohibited")), approval_required: split(data.get("approvals")),
      max_request: Number(data.get("max_request")), lifetime_seconds: Number(data.get("lifetime_seconds")),
      limits: Object.fromEntries(dimensions.map((x) => [x, Number(data.get(x))])),
      allow_delegation: data.get("delegation") === "on",
    });
    notice("Contract drafted for reviewer approval.");
  },
  contractDetail(id) { message("Intent contract", pre(state.contracts.find((row) => row.id === id))); },
  focusContract(id) { contract = id; render(); },
  async approveContract(id) {
    if (!await confirmAction("Approve contract", "Activate this contract under the current policy version.")) return;
    await mutation("/api/contracts/" + id + "/approve");
    notice("Contract approved.");
  },
  async revokeContract(id) {
    if (!await confirmAction("Revoke contract", "This cancels reservations for this contract and its descendants.")) return;
    await mutation("/api/contracts/" + id + "/revoke");
    notice("Contract revoked.");
  },
  async reconcile() { const result = await mutation("/api/budgets/reconcile"); notice(number(result.expired) + " reservations expired."); },
  async readMemory(id) { message("Memory record", pre(await request("/api/memory/" + id))); },
  async approveMemory(id) {
    if (!await confirmAction("Approve memory", "Make this observation available to its owner.")) return;
    await mutation("/api/memory/" + id + "/approve");
    notice("Memory approved.");
  },
  async quarantineMemory(id) {
    if (!await confirmAction("Quarantine memory", "Remove this version from agent access.")) return;
    await mutation("/api/memory/" + id + "/quarantine");
    notice("Memory quarantined.");
  },
  async restoreMemory(id) {
    if (!await confirmAction("Restore memory", "Create a new approved version from this superseded observation.")) return;
    await mutation("/api/memory/" + id + "/restore");
    notice("Memory restored.");
  },
  async shareMemory(id) {
    const data = await ask("Share approved memory", fields(select("agent", "Receiving agent", agentOptions())), "Share");
    if (!data) return;
    await mutation("/api/memory/" + id + "/share/" + data.get("agent"));
    notice("Memory shared.");
  },
  authority(id) { message("Authority dependencies", pre(extra.trust.authorities[id])); },
  trustDomain(id) {
    message("Trust domain · " + id, pre(Object.entries(extra.trust.authorities)
      .filter(([, dependencies]) => dependencies.includes(id)).map(([name]) => name)));
  },
  event(id) {
    evidence = id;
    if (route() === "evidence") render();
    else location.hash = "evidence";
  },
  async verify() {
    verified = await request("/api/evidence/verify");
    render();
    notice(verified.valid ? "Evidence signatures and hash links verified." : "Evidence integrity verification failed.", !verified.valid);
  },
  exportEvidence() { download("aegiscore-signed-evidence.json", extra.evidence); },
  investigate(id) { incident = id; location.hash = "incidents"; },
  async quarantine() {
    const data = await ask("Contain agent", fields(select("agent", "Agent", agentOptions()) +
      input("reason", "Reason", 'required maxlength="100"')) +
      "<p>Suspends the agent, cancels pending authorizations and revokes descendant contracts.</p>", "Contain agent");
    if (!data) return;
    await mutation("/api/agents/" + data.get("agent") + "/quarantine", {reason: data.get("reason")});
    notice("Agent contained and incident recorded.");
  },
  async plan(id) {
    const data = await ask("Plan recovery", fields(input("reason", "Reason", 'required maxlength="100"') +
      input("effect", "Effect request ID (optional)", 'maxlength="64"') +
      input("target", "Resource target (optional)", 'maxlength="64"')), "Submit plan");
    if (!data) return;
    await mutation("/api/incidents/" + id + "/recoveries", {reason: data.get("reason"),
      effect: data.get("effect") || null, target: data.get("target") || null});
    notice("Recovery plan submitted.");
  },
  async approveRecovery(id) {
    if (!await confirmAction("Approve recovery", "Authorize this plan for subsequent administrator execution.")) return;
    await mutation("/api/recoveries/" + id + "/approve");
    notice("Recovery approved.");
  },
  async executeRecovery(id) {
    if (!await confirmAction("Execute recovery", "Rotate this agent's credential and apply an approved compensation if present.")) return;
    oneTimeCredential("Recovery executed", await mutation("/api/recoveries/" + id + "/execute"));
  },
  exportResearch() { download("aegiscore-experiment-" + report.seed + ".json", report); },
  async version() {
    const data = await ask("Advance policy version", fields(input("reason", "Reason", 'required maxlength="100"')) +
      "<p>Existing contracts and pending authorizations will require reissuance.</p>", "Advance policy version");
    if (!data) return;
    await mutation("/api/policy/version", {reason: data.get("reason")});
    notice("Policy version advanced.");
  },
  async execute() {
    const {payload, token} = authorization;
    if (!await ask("Execute signed action", "<p>Confirm the authorized operation and its exact parameters.</p>" +
      pre(payload.operation), "Confirm execution")) return;
    outcome = await request(payload.operation.scope === "memory.ingest" ? "/api/memory/execute" : "/api/operations/execute",
      {...payload, token});
    render();
    notice(outcome.idempotent ? "Previously committed effect returned." : "Resource effect committed.");
  },
};

document.addEventListener("click", async (event) => {
  const target = event.target.closest("[data-action]");
  if (!target) return;
  const action = actions[target.dataset.action];
  if (target.dataset.action === "close") { action(); return; }
  if (!action || activeAction) return;
  activeAction = true;
  target.disabled = true;
  try { await action(target.dataset.id); }
  catch (error) { notice(error.message, true); }
  finally { activeAction = false; target.disabled = false; }
});

view.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target.getAttribute("id");
  const data = new FormData(event.target);
  const submit = event.submitter;
  if (submit) submit.disabled = true;
  try {
    if (form === "login") {
      const candidate = data.get("credential").trim();
      principal = await request("/api/session", undefined, candidate);
      key = candidate;
      await refresh();
    } else if (form === "experiment") {
      const selected = data.getAll("profiles");
      if (!selected.length) throw new Error("Select at least one configuration.");
      report = await request("/api/research/experiments", {count: Number(data.get("count")),
        seed: Number(data.get("seed")), domain: data.get("domain"), profiles: selected});
      render();
      notice("Experiment completed.");
    } else if (form === "operation") {
      authorization = null;
      const operation = {contract: data.get("contract"), id: data.get("id") || crypto.randomUUID(),
        scope: data.get("scope"), target: data.get("target"), units: Number(data.get("units")), after: data.get("after") || null};
      const memory = operation.scope === "memory.ingest";
      const payload = memory ? {operation, source: data.get("source"), content: data.get("content"), parent: data.get("parent") || null}
        : {operation};
      const result = await request(memory ? "/api/memory/authorize" : "/api/operations/authorize", memory ? payload : operation);
      authorization = {...result, payload};
      outcome = {status: "authorized", token: result.token, expires: result.expires};
      render();
      notice("Exact action authorized.");
    }
  } catch (error) {
    if (form === "operation") {
      outcome = {status: "blocked", detail: error.message};
      document.querySelector('[data-action="execute"]')?.remove();
    }
    notice(error.message, true);
  } finally { if (submit) submit.disabled = false; }
});

view.addEventListener("change", (event) => {
  if (event.target.name === "incident") { incident = event.target.value; refresh(); }
  if (event.target.name === "trust-fixture") {
    const {checked, value} = event.target;
    if (checked) unavailableDomains.add(value);
    else unavailableDomains.delete(value);
    render();
    view.querySelector('[name="trust-fixture"][value="' + CSS.escape(value) + '"]').focus();
  }
});
session.addEventListener("click", () => {
  if (principal) signOut();
  else if (route() === "api") location.hash = "command";
  else view.querySelector('input[name="credential"]')?.focus();
});
window.addEventListener("hashchange", () => {
  toast.hidden = true;
  refresh();
});
refresh();

