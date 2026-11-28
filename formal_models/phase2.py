"""Explicit-state bounded model of two agents, one guarded budget and evidence recovery."""
import json
from collections import defaultdict, deque
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class State:
    parent: str = "active"
    grants: tuple[str, str] = ("fresh", "fresh")
    spent: int = 0
    pending_observations: int = 0
    witnessed: int = 0
    available: bool = True
    identity_compromised: bool = False
    violation: str = ""


def change(state, i, value):
    cells = list(state.grants)
    cells[i] = value
    return tuple(cells)


def edges(s, mutant):
    yield "witness-availability", replace(s, available=not s.available)
    if not s.identity_compromised:
        yield "partial-identity-compromise", replace(s, identity_compromised=True)
    if s.parent == "active":
        yield "quarantine", replace(s, parent="held",
                                    grants=s.grants if mutant == "revocation" else
                                    tuple("cancelled" if g == "reserved" else g for g in s.grants))
    if s.parent == "held":
        yield "review", replace(s, parent="approved")
        if mutant == "recovery":
            yield "restore-without-review", replace(s, parent="recovered", violation="unapproved recovery")
    if s.parent == "approved":
        yield "restore-new-generation", replace(s, parent="recovered")
    if s.pending_observations and s.available:
        yield "reconcile", replace(s, pending_observations=s.pending_observations - 1, witnessed=s.witnessed + 1)
    for i, grant in enumerate(s.grants):
        if grant == "fresh" and s.parent == "active":
            if mutant == "budget" or s.spent + s.grants.count("reserved") < 1:
                yield f"reserve-{i}", replace(s, grants=change(s, i, "reserved"))
            if s.identity_compromised and i == 1 and mutant == "delegation":
                yield "broaden-delegated-grant", replace(s, violation="delegation expansion")
        if grant == "reserved":
            yield f"expire-{i}", replace(s, grants=change(s, i, "expired"))
            if (s.parent == "active" or mutant == "revocation") and (s.available or mutant == "witness"):
                invalid = ("revocation" if s.parent != "active" else
                           "missing precommit witness" if not s.available else "")
                yield f"commit-{i}", replace(s, grants=change(s, i, "consumed"), spent=s.spent + 1,
                                             pending_observations=s.pending_observations + 1, violation=invalid)
        if grant == "consumed" and mutant == "replay":
            yield f"replay-{i}", replace(s, violation="replay effect")


def run(mutant=None):
    initial = State()
    traces = {initial: ()}
    queue = deque([initial])
    previous = defaultdict(set)
    transitions = 0
    while queue:
        state = queue.popleft()
        fail = (state.violation or ("budget" if state.spent + state.grants.count("reserved") > 1 else "")
                or ("outcome accounting" if state.witnessed + state.pending_observations != state.spent else ""))
        if fail:
            return {"variant": mutant, "states": len(traces), "transitions": transitions,
                    "violation": fail, "counterexample": traces[state]}
        for event, other in edges(state, mutant):
            transitions += 1
            previous[other].add(state)
            if other not in traces:
                traces[other] = (*traces[state], event)
                queue.append(other)
    reachable = {state for state in traces if not state.pending_observations}
    queue = deque(reachable)
    while queue:
        for ancestor in previous[queue.popleft()]:
            if ancestor not in reachable:
                reachable.add(ancestor)
                queue.append(ancestor)
    return {"variant": mutant, "states": len(traces), "transitions": transitions, "violation": None,
            "reconciliation_reachable_from_all_states": len(reachable) == len(traces)}


def results():
    return [run(mutation) for mutation in (None, "budget", "revocation", "replay", "witness", "delegation", "recovery")]


if __name__ == "__main__":
    print(json.dumps(results(), indent=2))

