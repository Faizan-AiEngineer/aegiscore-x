from itertools import combinations

from .evidence import AUTHORITIES, Ledger

DEPENDENCIES = {
    "identity": {"identity-admin", "runtime-host"},
    "policy": {"policy-admin", "runtime-host"},
    "exposure": {"state-store", "runtime-host"},
    "environment": {"platform-admin", "runtime-host"},
    "evidence": {"evidence-store", "runtime-host"},
}


def trust_map():
    domains = sorted(set().union(*DEPENDENCIES.values()))
    cut_sets = []
    for size in range(1, len(domains) + 1):
        for candidate in combinations(domains, size):
            group = set(candidate)
            if any(set(previous) <= group for previous in cut_sets):
                continue
            if all(group & DEPENDENCIES[authority] for authority in AUTHORITIES):
                cut_sets.append(candidate)
    return {
        "authorities": {name: sorted(domains) for name, domains in DEPENDENCIES.items()},
        "minimal_assumed_sets": cut_sets,
        "assumption": "Each declared dependency can disable its authority; sets cover all proof roles.",
    }


def reconstruct(export, public, agent=None, *, anchored_head=None):
    check = Ledger.verify(export, public, anchored_head)
    if not check["valid"]:
        return {"integrity": check, "timeline": [],
                "findings": [{"classification": "unknown", "finding": "Ledger integrity failed.",
                              "evidence": []}]}
    timeline = [
        event["body"] for event in export["events"]
        if agent is None or event["body"]["details"].get("agent") == agent
    ]
    by_token = {}
    findings = []
    for event in timeline:
        token = event["details"].get("token")
        if token:
            by_token.setdefault(token, []).append(event)
    for records in by_token.values():
        stages = {event["kind"]: event for event in records}
        auth, start, outcome = (stages.get(name) for name in
                                ("authorized", "execution_started", "outcome_observed"))
        refs = [event["id"] for event in records]
        detail = records[0]["details"]
        identity = {"agent": detail["agent"], "request": detail["request"], "evidence": refs}
        if (len(stages) != len(records)
                or len({tuple(record["details"].get(k) for k in ("agent", "request", "digest", "scope"))
                        for record in records}) != 1
                or (auth and start and auth["sequence"] >= start["sequence"])
                or (start and outcome and start["sequence"] >= outcome["sequence"])):
            classification, finding = "contradicted", "Signed records disagree about the operation."
        elif auth and start and outcome:
            classification, finding = "confirmed", "A signed resource outcome was observed."
        elif outcome:
            classification, finding = "unknown", "Outcome record lacks a required predecessor."
        elif start:
            classification, finding = "unknown", "Execution started; no observed outcome is present."
        else:
            classification, finding = "inferred", "Authorization exists; execution is unconfirmed."
        findings.append({"classification": classification, "finding": finding, **identity})
    return {"integrity": check, "timeline": timeline, "findings": findings}

