"""Bounded checking for authorization, reserves, and signed deferred evidence deadlines."""
import json
from collections import deque
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class State:
    stage: tuple[str, str] = ("fresh", "fresh")
    debt: tuple[int, int] = (0, 0)
    gross: int = 0
    active: str = "active"
    witness: bool = True
    restricted: bool = False
    violation: str = ""


def put(values, index, value):
    output = list(values)
    output[index] = value
    return tuple(output)


def edges(s, mutant):
    yield "witness-change", replace(s,witness=not s.witness)
    if s.active == "active":
        yield "revoke", replace(s,active="held",stage=s.stage if mutant=="revocation" else
                                tuple("cancelled" if cell=="reserved" else cell for cell in s.stage))
    if s.active == "held":
        yield "approve-recovery", replace(s,active="reviewed")
        if mutant=="recovery":
            yield "restore-without-review", replace(s,violation="unapproved recovery")
    if s.active=="reviewed":
        yield "restore-new-generation", replace(s,active="restored")
    if any(s.debt):
        aged = tuple(min(value+1,3) if value else 0 for value in s.debt)
        yield "deadline-tick", replace(s,debt=aged,restricted=s.restricted or (3 in aged and mutant!="deadline"))
        if s.witness:
            for i, age in enumerate(s.debt):
                if age:
                    next_debt = put(s.debt,i,0)
                    yield f"reconcile-{i}", replace(s,debt=next_debt,restricted=3 in next_debt)
    for i, stage in enumerate(s.stage):
        if s.active=="active" and stage=="fresh":
            if s.stage.count("reserved")+s.gross<2 or mutant=="budget":
                yield f"reserve-{i}", replace(s,stage=put(s.stage,i,"reserved"))
            if i==1 and mutant=="delegation":
                yield "broaden-child-scope", replace(s,violation="delegation expansion")
            if mutant=="authorization":
                yield f"commit-without-grant-{i}", replace(s,violation="ungranted effect")
        if stage=="reserved":
            yield f"expire-{i}", replace(s,stage=put(s.stage,i,"expired"))
            if s.active!="active" and mutant!="revocation":
                continue
            if s.witness or mutant=="high-witness":
                violation = "revoked effect" if s.active!="active" else ""
                if not s.witness:
                    violation = "high impact without witness"
                yield f"commit-witnessed-{i}", replace(s,stage=put(s.stage,i,"committed"),
                                                     gross=s.gross+(2 if mutant=="budget" else 1),violation=violation)
            if not s.witness and not s.restricted and (sum(bool(age) for age in s.debt)<1 or mutant=="deferred-cap"):
                # Both participants can submit distinct policy-approved low-impact operations.
                yield f"commit-low-deferred-{i}", replace(s,stage=put(s.stage,i,"committed"),debt=put(s.debt,i,1),gross=s.gross+1,
                    violation="revoked effect" if s.active!="active" else "")
        if stage=="committed" and mutant=="replay":
            yield f"duplicate-effect-{i}", replace(s,violation="replay effect")


def run(mutant=None):
    initial = State()
    frontier = deque([initial])
    paths = {initial:()}
    checks = 0
    transitions = 0
    while frontier:
        state = frontier.popleft()
        failure = state.violation
        if state.gross + state.stage.count("reserved") > 2:
            failure = "shared budget cap"
        if sum(bool(age) for age in state.debt)>1:
            failure = "deferred exposure cap"
        if 3 in state.debt and not state.restricted:
            failure = "overdue debt without restriction"
        if failure:
            return {"variant":mutant,"states":len(paths),"transitions":transitions,
                    "violation":failure,"counterexample":paths[state]}
        if any(state.debt) and mutant is None:
            checks += 1
            # With ticks scheduled, deadline progress reaches restriction within two ticks.
            cursor = state
            for _ in range(2):
                cursor = next(child for label,child in edges(cursor,mutant) if label=="deadline-tick")
            assert cursor.restricted
        for label,child in edges(state,mutant):
            transitions += 1
            if child not in paths:
                paths[child] = (*paths[state],label)
                frontier.append(child)
    return {"variant":mutant,"states":len(paths),"transitions":transitions,"violation":None,
            "bounded_deadline_progress_states":checks}


def results():
    return [run(item) for item in (None,"authorization","budget","revocation","recovery","delegation",
                                  "high-witness","deferred-cap","deadline","replay")]


if __name__ == "__main__":
    print(json.dumps(results(),indent=2))
