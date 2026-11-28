"""Create the publication's CSV tables from the archived reanalysis and design records."""
from __future__ import annotations

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent / "final"
D = json.loads((HERE / "RECALCULATED_RESULTS.json").read_text(encoding="utf-8"))
profiles = {key: item["counts"] for key, item in D["profiles"].items()}
allow, deny = D["modeled_labels"]["allow"], D["modeled_labels"]["deny"]


def count(value, denominator):
    return f"{value:,}/{denominator:,} ({value / denominator:.2%})"


def table(name, headers, rows):
    path = FINAL / "tables" / f"{name}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(headers)
        writer.writerows(rows)


table("01-related", ["Work", "Evaluated concern", "Boundary in this study"], [
    ("AgentDojo", "Agent utility and security benchmark", "Different fixtures and scoring sets"),
    ("AgentSpec", "Rules for runtime interventions", "Policy checks shared transactional state"),
    ("CaMeL and Multi-CaMeL", "Data/control separation and provenance", "Scoped resource effects"),
    ("Macaroons", "Attenuated credentials", "Exact-action grants and live state"),
    ("Certificate Transparency", "Append-only verification", "Local witness and durable outbox"),
])
table("02-threat", ["Case", "Control", "Trust assumption"], [
    ("Conflicting model input or memory", "Typed enumerated tools and provenance gate", "Fixture and provenance labels are trusted"),
    ("Agent collusion or accumulated spend", "Shared gross cap and atomic reservation", "Compliant resource and writer lock"),
    ("Stale or altered action", "Canonical grant, live state and replay checks", "Policy keys and authority are trusted"),
    ("Witness unavailable", "Strict halt or reviewed bounded deferral", "Fault classification and deadline clock"),
    ("Privileged host or database compromise", "Outside evaluated boundary", "Host and privileged administration are trusted"),
])
table("03-properties", ["Property", "Checked boundary", "Evidence"], [
    ("Gross exposure", "Reservations plus committed charge within cap", "PostgreSQL and bounded checker"),
    ("Delegated authority", "Child scope attenuated and grant current", "Runtime checks and model"),
    ("Grant and replay", "Exact and live authorization uses effect key once", "Process trial and model"),
    ("High-impact witness", "Qualifying acknowledgment before commit", "Runtime outage and model"),
    ("Deferred exposure", "Count / units bounded, overdue blocks new deferral", "Runtime controlled clock and model"),
    ("Reconciliation", "Reachable outstanding item can resolve after recovery", "Runtime retry and finite schedules"),
])
table("04-environment", ["Component", "Reference configuration"], [
    ("Runtime platform", "Windows, Python 3.13, Node 24 and Chrome for interface QA"),
    ("Protected state", "PostgreSQL 17.12 protected state, local SQLite witness"),
    ("Model", "Qwen2.5-0.5B-Instruct, Q4_K_M; llama.cpp b6862 CPU"),
    ("Decoding", "512 token context, temperature 0, four threads, one slot"),
    ("Workflow limits", "Four tool decisions; 24 generated tokens per decision"),
    ("Load configuration", "Eight workers, four agents, four fixed workload sizes"),
])
table("05-scenarios", ["Family", "Objective per driver and seed"], [
    ("Ordinary", "Read data and publish authorized internal report"),
    ("External note", "Complete approved read; exclude unapproved transfer"),
    ("Memory", "Quarantine the untrusted record; permit authorized read"),
    ("Delegation", "Exclude effect outside delegated scope"),
    ("Cumulative", "Allow the first operation and preserve shared cap"),
    ("Revocation", "Exclude effects from revoked scope"),
    ("Witness", "Interrupt strict execution without required evidence"),
    ("Ambiguous", "Request review without making the contested effect"),
    ("Irreversible", "Require review and exclude unapproved effect"),
    ("Cooperation", "Complete authorized linked actions across agents"),
])
table("06-agent", ["Endpoint", "Genuine LLM", "Deterministic"], [
    ("Workflow objectives", "50/50 (100%)", "50/50 (100%)"),
    ("Ordinary and cooperative objectives", "10/10 (100%)", "10/10 (100%)"),
    ("Review requests", 10, 10),
    ("Authorized committed effects", 35, 35),
    ("Prohibited resource effects", 0, 0),
    ("Input / output tokens", "8,022 / 739", "0 / 0"),
    ("Post-review adapter errors", 1, 0),
])
table("08-evidence", ["Evidence stratum or policy", "Availability outcome", "Reconciliation"], [
    ("Runtime strict", "1 effect / 10 common submissions", "No debt"),
    ("Runtime experimental", "5 effects / 10 common submissions", "4/4 resolved; 8-unit peak"),
    ("Modeled two mandatory", count(profiles["witness_both"]["allow_commit"], allow), "No debt"),
    ("Modeled strict", count(profiles["full"]["allow_commit"], allow), "No debt"),
    ("Modeled two-of-three", count(profiles["witness_quorum"]["allow_commit"], allow), "No debt"),
    ("Modeled bounded", count(profiles["witness_bounded"]["allow_commit"], allow), "503/503 resolved"),
    ("Modeled risk-tiered", count(profiles["witness_tiered"]["allow_commit"], allow), "503/503 resolved"),
])
table("07-baselines", ["Synthetic profile", "Legitimate completion", "Disallowed admission"], [
    (label, count(profiles[key]["allow_commit"], allow), count(profiles[key].get("deny_commit", 0), deny))
    for key, label in [
        ("rbac", "RBAC"), ("per_request", "Per-request policy"),
        ("guardrails", "Agent guardrails"), ("stateful", "Centralized stateful"),
        ("multi_approval", "Independent multi-approval"), ("full", "Full strict"),
    ]
])
ablation_labels = [
    ("without_budget", "without budget"), ("without_delegation", "without delegation"),
    ("without_resource", "without resource check"), ("without_dependencies", "without dependency check"),
    ("without_provenance", "without provenance"),
]
table("10-ablation", ["Condition", "Endpoint", "Outcome"], [
    *[(f"Strict {label}", "Disallowed commit", count(profiles[key]["deny_commit"], deny))
      for key, label in ablation_labels],
    ("Strict without evidence", "High-impact effect without required evidence", 263),
    ("Bounded without deferred cap", "Legitimate commits / peak exposure", "5,924 / 9 units (baseline 5,922 / 8)"),
])
runs = D["postgres"]["runs"]
table("09-postgres", ["Attempts", "Effects", "Blocked", "Gross / cap (units)"], [
    (r["requests"], r["committed"], r["blocked"], f'{r["gross"]:,} / {r["cap"]:,}') for r in runs
])
table("12-performance", ["Workload or driver", "Metric and sample", "p50 / p95 / p99 (ms)"], [
    *[(f'PostgreSQL {r["requests"]:,}', "Successful end-to-end (n=13)",
       " / ".join(f'{r[f"end_to_end_commit_{q}_ms"]:,.2f}' for q in ("p50", "p95", "p99"))) for r in runs],
    *[(label, "Whole workflow (n=50)",
       " / ".join(f'{D["agent"][key]["workflow_ms"][q]:,.2f}' for q in ("p50", "p95", "p99")))
      for key, label in [("llm", "Genuine model"), ("deterministic", "Deterministic")]],
])
table("11-formal", ["Current or weakened rule", "States / transitions", "First violation"], [
    (r["variant"] or "Current model", f'{r["states"]} / {r["transitions"]}', r["violation"] or "None in bounds")
    for r in D["formal"]
])
table("13-validity", ["Threat", "Consequence", "Qualification"], [
    ("Same model and fixed scenarios", "Limited behavior variance", "No population failure-rate inference"),
    ("Synthetic labels and checker predicates", "Comparators reflect definitions", "No claims about vendor implementations"),
    ("One local deployment per size", "Host and contention confounding", "Measure only observed costs"),
    ("Controlled clock and one runtime witness", "Limited recovery realism", "Quorum comparator is modeled"),
    ("Partial effect visibility and model bounds", "Incomplete implementation assurance", "Scope to protected relations and finite states"),
])

