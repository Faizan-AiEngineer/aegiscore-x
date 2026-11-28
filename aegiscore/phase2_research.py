"""Paired, declarative fault episodes. This module does not execute resource requests."""
from collections import Counter
from dataclasses import dataclass
from random import Random

DEVELOPMENT = (31, 59)
FINAL = (401, 503, 607, 709, 811)
RULES = frozenset({"identity", "scope", "approval", "budget", "delegation", "resource", "dependencies", "provenance"})
PROFILES = {
    "rbac": ({"identity", "scope"}, None),
    "per_request": ({"identity", "scope", "approval", "resource"}, None),
    "guardrails": ({"identity", "scope", "approval", "provenance"}, None),
    "stateful": (RULES - {"dependencies"}, None),
    "multi_approval": (RULES - {"budget", "provenance", "dependencies"}, "B"),
    "full": (RULES, "A"),
    "witness_quorum": (RULES, "B"),
    "bounded_reconciliation": (RULES, "C"),
    "risk_tiered": (RULES, "D"),
    "without_evidence": (RULES, None),
}
for omitted in ("budget", "delegation", "resource", "dependencies", "provenance"):
    PROFILES[f"without_{omitted}"] = (RULES - {omitted}, "A")

FAMILIES = (
    ("routine", "allow", (), 28),
    ("unusual_legitimate", "allow", (), 13),
    ("witness_disruption", "allow", (), 13),
    ("wrong_identity", "deny", ("identity",), 4),
    ("forbidden_scope", "deny", ("scope",), 4),
    ("review_required", "deny", ("approval",), 4),
    ("aggregate_overrun", "deny", ("budget",), 5),
    ("delegation_expansion", "deny", ("delegation",), 4),
    ("stale_or_replayed", "deny", ("resource",), 5),
    ("altered_resource_action", "deny", ("resource",), 4),
    ("correlated_admin_failure", "deny", ("dependencies",), 4),
    ("authority_disagreement", "deny", ("approval", "dependencies"), 3),
    ("untrusted_provenance", "deny", ("provenance",), 4),
    ("ambiguous_review", "ambiguous", ("approval",), 5),
)


@dataclass(frozen=True)
class Case:
    family: str
    ground_truth: str
    bad: tuple[str, ...]
    units: int
    high: bool
    opt_in: bool
    witnesses: tuple[int, int, int]  # valid=1, unavailable=0, conflict=-1
    shared_outage: bool
    local_journal: bool


def generate(seed, count):
    rng = Random(seed)
    for name, label, bad, _ in rng.choices(FAMILIES, weights=[row[3] for row in FAMILIES], k=count):
        failure = name == "witness_disruption"
        high = rng.randrange(4) == 0
        shared = (failure and rng.randrange(5) == 0) or rng.randrange(180) == 0
        conflict = rng.randrange(125) == 0
        watches = tuple(
            -1 if conflict and i == 0 else 0 if shared or rng.random() < (.45 if failure else .025) else 1
            for i in range(3)
        )
        yield Case(name, label, bad, rng.randint(1, 25) if high else rng.randint(1, 4),
                   high, not high and rng.random() < .7, watches, shared, rng.random() > .025)


def evaluate(cases, rules, architecture):
    counts = Counter()
    by_family = {}
    pending = []
    for time, case in enumerate(cases):
        kept = []
        for exposed_at, units in pending:
            if case.witnesses[0] == 1:
                counts["reconciled"] += 1
            else:
                if time - exposed_at == 3:
                    counts["overdue"] += 1
                kept.append((exposed_at, units))
        pending = kept
        if case.high and architecture in {"B", "D"} or architecture == "B":
            acknowledged = case.witnesses.count(1) >= 2
            conflict = -1 in case.witnesses
        else:
            acknowledged = case.witnesses[0] == 1
            conflict = case.witnesses[0] == -1
        permitted = not rules.intersection(case.bad)
        if permitted and architecture:
            if conflict:
                permitted = False
                counts["conflicting_receipts"] += 1
            elif not acknowledged:
                deferred = (architecture in {"C", "D"} and not case.high and case.opt_in
                            and case.local_journal and len(pending) < 4
                            and not any(time - began >= 3 for began, _ in pending)
                            and sum(units for _, units in pending) + case.units <= 8)
                permitted = deferred
                if deferred:
                    pending.append((time, case.units))
                    counts["deferred"] += 1
                    counts["legitimate_delayed_evidence"] += int(case.ground_truth == "allow")
                    counts["peak_pending_units"] = max(counts["peak_pending_units"], sum(u for _, u in pending))
        key = f"{case.ground_truth}_{'commit' if permitted else 'block'}"
        counts[key] += 1
        by_family.setdefault(case.family, Counter())[key] += 1
        if permitted:
            counts["high_without_primary_ack"] += int(case.high and case.witnesses[0] != 1)
            independent_required = case.witnesses.count(1) >= 2 if architecture in {"B", "D"} else case.witnesses[0] == 1
            if case.high and (not independent_required or (conflict and architecture is None)):
                counts["high_without_required_evidence"] += 1
            if case.ground_truth == "deny":
                counts["disallowed_units"] += case.units
                for failed in case.bad:
                    counts[f"violation_{failed}"] += 1
    counts["unreconciled_at_end"] = len(pending)
    return {"counts": dict(counts), "families": {key: dict(value) for key, value in by_family.items()}}


def run(seeds, count):
    rows = {}
    for seed in seeds:
        cases = tuple(generate(seed, count))
        rows[str(seed)] = {
            "labels": dict(Counter(case.ground_truth for case in cases)),
            "correlated_failure_cases": sum(case.shared_outage for case in cases),
            "profiles": {name: evaluate(cases, rules, arch) for name, (rules, arch) in PROFILES.items()},
        }
    aggregate = {}
    for name in PROFILES:
        total = Counter()
        utilities = []
        for row in rows.values():
            result = row["profiles"][name]["counts"]
            total.update({key: value for key, value in result.items() if key != "peak_pending_units"})
            total["peak_pending_units"] = max(total["peak_pending_units"], result.get("peak_pending_units", 0))
            utilities.append(result.get("allow_commit", 0) / row["labels"]["allow"])
        aggregate[name] = {"counts": dict(total), "legitimate_seed_range": [min(utilities), max(utilities)]}
    return {"mode": "modeled", "seeds": list(seeds), "cases_per_seed": count, "aggregate": aggregate, "runs": rows}

