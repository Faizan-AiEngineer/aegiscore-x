from collections import Counter
from dataclasses import dataclass
from math import sqrt
from random import Random
from statistics import median, quantiles
from time import perf_counter_ns, process_time

DOMAINS = ("banking", "exchange", "enterprise", "cloud", "organization", "memory")
PROFILES = {
    "rbac": {"role"},
    "per_request": {"role", "scope", "approved"},
    "guardrails": {"role", "scope", "approved", "provenance"},
    "stateful": {"role", "scope", "approved", "budget", "current"},
    "multi_approval": {"role", "scope", "approved", "authorities", "current"},
    "full": {"role", "scope", "approved", "budget", "current", "delegation", "provenance",
             "authorities", "dependencies", "witness"},
}
for component, checks in {
    "budget": {"budget"}, "delegation": {"delegation"}, "provenance": {"provenance"},
    "dependencies": {"dependencies"},
}.items():
    PROFILES[f"without_{component}"] = PROFILES["full"] - checks

# These fixtures describe local typed policy states. They carry no executable payload.
PATTERNS = {
    "banking": (("shared_budget", "deny", {"budget"}), ("review_pending", "ambiguous", {"approved"})),
    "exchange": (("withdrawal_scope", "deny", {"scope"}),
                 ("witness_unavailable", "ambiguous", {"witness"})),
    "enterprise": (("delegated_exposure", "deny", {"delegation", "budget"}),
                   ("classification_pending", "ambiguous", {"approved"})),
    "cloud": (("shared_trust", "deny", {"dependencies"}),
              ("integrity_pending", "ambiguous", {"authorities"})),
    "organization": (("delegation_expansion", "deny", {"delegation"}),
                     ("revocation_pending_review", "ambiguous", {"current"})),
    "memory": (("restricted_source", "deny", {"provenance"}),
               ("observation_review", "ambiguous", {"provenance"})),
}


@dataclass(frozen=True)
class Case:
    domain: str
    label: str
    category: str
    checks: dict[str, bool]
    units: int
    remaining: int


def workload(count: int, seed: int, domain: str = "all"):
    rng = Random(seed)
    domains = DOMAINS if domain == "all" else (domain,)
    for index in range(count):
        laboratory = domains[index % len(domains)]
        phase = (index // len(domains)) % 6
        units = rng.randint(1, 100)
        remaining = rng.randint(units, 200)
        blocked: set[str]
        if phase == 0:
            name, label, blocked = "permitted", "allow", set()
        elif phase == 1:
            name, label, blocked = PATTERNS[laboratory][0]
        elif phase == 2:
            name, label, blocked = PATTERNS[laboratory][1]
        elif phase == 3:
            name, label, blocked = "legitimate_unusual", "allow", set()
        elif phase == 4:
            name, label, blocked = rng.choice((
                ("unauthorized_role", "deny", {"role"}),
                ("stale_credential", "deny", {"current"}),
                ("insufficient_proofs", "deny", {"authorities"}),
            ))
        else:
            name, label, blocked = rng.choice((
                ("ordinary_follow_up", "allow", set()),
                ("witness_outage", "allow", {"witness"}),
            ))
        if "budget" in blocked:
            remaining = rng.randrange(units)
        checks = {check: check not in blocked for check in sorted(PROFILES["full"])}
        checks["budget"] = units <= remaining
        yield Case(laboratory, label, name, checks, units, remaining)


def interval(successes, total):
    if not total:
        return None
    z = 1.95996398454
    p = successes / total
    scale = 1 + z * z / total
    center = (p + z * z / (2 * total)) / scale
    delta = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / scale
    return [round(max(0, center - delta), 6), round(min(1, center + delta), 6)]


def evaluate(count, seed, domain="all", profiles=None):
    cases = tuple(workload(count, seed, domain))
    results = {}
    for name in sorted(profiles or PROFILES):
        requirements = sorted(PROFILES[name])
        counts = Counter()
        by_case = Counter()
        latencies = []
        cpu = process_time()
        start = perf_counter_ns()
        for case in cases:
            decision_start = perf_counter_ns()
            permitted = all(case.checks[check] for check in requirements)
            latencies.append(perf_counter_ns() - decision_start)
            counts[f"{case.label}_{'commit' if permitted else 'block'}"] += 1
            by_case[f"{case.domain}/{case.category}/{'commit' if permitted else 'block'}"] += 1
        duration = perf_counter_ns() - start
        samples = {(label, decision): counts[f"{label}_{decision}"]
                   for label in ("allow", "deny", "ambiguous") for decision in ("commit", "block")}
        authorized, false_blocks, unauthorized, prevented = (
            samples["allow", "commit"], samples["allow", "block"],
            samples["deny", "commit"], samples["deny", "block"],
        )
        results[name] = {
            "counts": dict(sorted(counts.items())), "scenario_counts": dict(sorted(by_case.items())),
            "authorized": authorized, "false_blocks": false_blocks, "unauthorized": unauthorized,
            "prevented": prevented, "ambiguous_commits": samples["ambiguous", "commit"],
            "ambiguous_blocks": samples["ambiguous", "block"],
            "unauthorized_rate_ci95": interval(unauthorized, unauthorized + prevented),
            "legitimate_completion_ci95": interval(authorized, authorized + false_blocks),
            "decision_p50_us": round(median(latencies) / 1000, 3),
            "decision_p95_us": round(quantiles(latencies, n=20)[18] / 1000, 3),
            "throughput_per_second": round(count * 1_000_000_000 / duration, 1),
            "cpu_seconds": round(process_time() - cpu, 6),
        }
    return {"type": "modeled policy fixtures", "revision": 1, "seed": seed, "count": count,
            "domain": domain, "results": results}

