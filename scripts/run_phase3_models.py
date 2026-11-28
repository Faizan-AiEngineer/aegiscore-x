"""Reproduce preserved horizon causes and run paired evidence/authorization comparators."""
import argparse
import json
from collections import Counter
from pathlib import Path

from aegiscore.phase2_research import FINAL as OLD_SEEDS
from aegiscore.phase2_research import PROFILES, RULES, evaluate, generate

SEEDS = (1103,1217,1321,1451,1601)
SIZE = 2400


def model(cases, policy):
    pending = []
    counts = Counter()
    for index,case in enumerate(cases):
        if case.witnesses[0]==1:
            counts["reconciled"] += len(pending)
            pending.clear()
        tier = ("high" if case.high else "low")
        allowed = not RULES.intersection(case.bad)
        watch = case.witnesses
        conflict = -1 in watch if policy in {"both","quorum","tiered"} else watch[0] == -1
        acknowledged = {"both": watch[0]==watch[1]==1, "quorum": watch.count(1)>=2,
                        "tiered":watch.count(1)>=2 if case.high else watch[0]==1}.get(policy,watch[0]==1)
        if allowed and conflict:
            counts["conflicting_receipts"] += 1
            allowed = False
        elif allowed and not acknowledged:
            allowed = policy in {"bounded","tiered","no_deferred_cap"} and tier=="low" and case.opt_in and case.local_journal
            if allowed and policy!="no_deferred_cap":
                allowed = (len(pending)<4 and sum(units for _,units in pending)+case.units<=8
                           and not any(index-issued>=3 for issued,_ in pending))
            if allowed:
                pending.append((index,case.units))
                counts["deferred"] += 1
                counts["peak_units"] = max(counts["peak_units"],sum(units for _,units in pending))
        counts[case.ground_truth+("_commit" if allowed else "_block")] += 1
        if allowed and case.high and (not acknowledged or conflict):
            counts["high_without_required_evidence"] += 1
    counts["unresolved"] = len(pending)
    return dict(counts)


def horizon():
    out = []
    for seed in OLD_SEEDS:
        cases = list(generate(seed,4000))
        for profile,arch in (("bounded","C"),("tiered","D")):
            measured = evaluate(cases,RULES,arch)["counts"]
            if measured.get("unreconciled_at_end"):
                # If removing the last prefix row reduces both committed and deferred counters by one,
                # that row opened the obligation and the finite horizon offered no later acknowledgement.
                before = evaluate(cases[:-1],RULES,arch)["counts"]
                out.append({"seed":seed,"policy":profile,"pending":measured["unreconciled_at_end"],
                            "last_ordinal":len(cases),"last_family":cases[-1].family,
                            "witnesses":cases[-1].witnesses,
                            "last_case_opened_defer":measured.get("deferred",0)==before.get("deferred",0)+1,
                            "prior_pending":before.get("unreconciled_at_end",0)})
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    per_seed={}
    aggregate={}
    for seed in SEEDS:
        cases=tuple(generate(seed,SIZE))
        variants={name:evaluate(cases,rules,arch)["counts"] for name,(rules,arch) in PROFILES.items()}
        variants.update({f"witness_{item}":model(cases,item)
                         for item in ("single","both","quorum","bounded","tiered","no_deferred_cap")})
        per_seed[str(seed)]={"labels":dict(Counter(case.ground_truth for case in cases)),"profiles":variants}
    for key in next(iter(per_seed.values()))["profiles"]:
        per_profile=[entry["profiles"][key] for entry in per_seed.values()]
        counts=sum((Counter(row) for row in per_profile),Counter())
        counts["peak_units"] = max(row.get("peak_units",0) for row in per_profile)
        utilities=[row.get("allow_commit",0)/(row.get("allow_commit",0)+row.get("allow_block",0)) for row in per_profile]
        aggregate[key]={"counts":dict(counts),"seed_completion_range":[min(utilities),max(utilities)]}
    report={"kind":"paired deterministic modeled cases","seeds":SEEDS,"cases_per_seed":SIZE,
            "phase2_pending_reproduction":horizon(),"aggregate":aggregate,"runs":per_seed}
    with args.output.open("x",encoding="utf-8") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({"phase2_pending":report["phase2_pending_reproduction"],
                      "paired_profiles":len(aggregate)},indent=2))


if __name__ == "__main__":
    main()
