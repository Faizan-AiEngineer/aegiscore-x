"""Exhaustive finite-state checker for a two-agent, two-unit abstract system."""
import json
from collections import deque
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class State:
    active: tuple[bool, bool] = (True, True)
    generation: tuple[int, int] = (0, 0)
    pending: tuple[int, int] = (-1, -1)
    committed: int = 0
    approved: bool = False
    evidence: int = 0
    authorized_commit: bool = True


def set_at(values, index, value):
    return tuple(value if i == index else item for i, item in enumerate(values))


def transitions(state, mutation=None):
    for agent in (0, 1):
        active, generation, pending = state.active[agent], state.generation[agent], state.pending[agent]
        ancestor_active = agent == 0 or state.active[0]
        if (active and ancestor_active and pending == -1
                and (mutation == "budget" or state.committed + sum(v >= 0 for v in state.pending) < 2)):
            yield f"reserve({agent})", replace(state, pending=set_at(state.pending, agent, generation))
        if (pending >= 0 and (mutation == "revocation"
                              or (active and ancestor_active and pending == generation))):
            yield f"commit({agent})", replace(
                state, pending=set_at(state.pending, agent, -1), committed=state.committed + 1,
                authorized_commit=active and ancestor_active and pending == generation,
                evidence=state.evidence + (mutation != "evidence"),
            )
        if pending >= 0:
            yield f"expire({agent})", replace(state, pending=set_at(state.pending, agent, -1))
        if active and generation < 2:
            cancelled = state.pending if mutation == "revocation" else (
                (-1, -1) if agent == 0 else set_at(state.pending, agent, -1)
            )
            yield f"quarantine({agent})", replace(
                state, active=set_at(state.active, agent, False),
                generation=set_at(state.generation, agent, generation + 1), pending=cancelled, approved=False,
            )
    if not state.active[0] and not state.approved:
        yield "review", replace(state, approved=True)
    if not state.active[0] and state.approved and state.generation[0] < 2:
        yield "recover", replace(state, active=(True, state.active[1]),
                                 generation=(state.generation[0] + 1, state.generation[1]), approved=False)


def violations(state):
    return [
        name for name, satisfied in {
            "budget": state.committed + sum(value >= 0 for value in state.pending) <= 2,
            "evidence": state.evidence == state.committed,
            "revocation": state.authorized_commit,
        }.items() if not satisfied
    ]


def run(mutation=None):
    initial = State()
    frontier = deque([(initial, [])])
    visited = {initial}
    edges = 0
    while frontier:
        state, trace = frontier.popleft()
        if failed := violations(state):
            return {"variant": mutation, "states": len(visited), "transitions": edges,
                    "violations": failed, "counterexample": trace}
        for action, candidate in transitions(state, mutation):
            edges += 1
            if candidate not in visited:
                frontier.append((candidate, [*trace, action]))
                visited.add(candidate)
    return {"variant": mutation, "states": len(visited), "transitions": edges, "violations": []}


if __name__ == "__main__":
    print(json.dumps([run(s) for s in (None, "budget", "revocation", "evidence")], indent=2))

