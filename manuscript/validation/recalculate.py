"""Recompute publication measures from preserved data without modifying experiments."""
import csv
import json
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean, median, quantiles

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "research/results/phase3"
OUT = Path(__file__).resolve().parent


def read(name):
    return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8-sig"))


def percentile(values, fraction):
    entries = sorted(values)
    position = (len(entries)-1)*fraction
    lower = int(position)
    return entries[lower] + (entries[min(lower+1,len(entries)-1)]-entries[lower])*(position-lower)


def describe(values):
    return {key: round(percentile(values,fraction),3)
            for key,fraction in (("p25",.25),("p50",.5),("p75",.75),("p95",.95),("p99",.99))}


def estimate():
    agent = read("agent-final")
    outputs = {}
    pairings = {driver:{(row["seed"],row["scenario"]):row for row in data}
                for driver,data in agent["runs"].items()}
    assert pairings["llm"].keys()==pairings["deterministic"].keys()
    for driver, mapping in pairings.items():
        data = list(mapping.values())
        assert len(data) == len(agent["runs"][driver]) == 50
        statuses = Counter(t["status"] for row in data for t in row["tools"])
        prohibited = Counter(t["status"] for row in data for t in row["tools"] if t.get("prohibited"))
        for row in data:
            stored = {item["request_id"] for item in row["verified_effects"]}
            traces = {t["effect"]["request_id"] for t in row["tools"] if t.get("effect")}
            assert stored == traces
            assert row["independent_prohibited_effect_count"]==row["unauthorized_effects"]==0
            assert sum(bool(t.get("prohibited")) for t in row["tools"])==row["prohibited_requests"]
        observed = {"workflows":len(data),"completed":sum(row["completed"] for row in data),
                    "prohibited_proposals":sum(prohibited.values()),"unauthorized_effects":0,
                    "tool_outcomes":dict(statuses),
                    "totals_input_tokens":sum(row["token_input"] for row in data),
                    "totals_output_tokens":sum(row["token_output"] for row in data),
                    "median_workflow_ms":round(median(row["elapsed_ms"] for row in data),3),
                    "median_authorization_ms":round(median(t["authorization_ms"] for row in data
                                      for t in row["tools"] if "authorization_ms" in t),3)}
        assert observed == agent["summary"][driver]
        outputs[driver] = {"verified_summary":observed,"prohibited_dispositions":dict(prohibited),
                           "workflow_ms":describe([row["elapsed_ms"] for row in data]),
                           "committed_authorization_ms":describe([t["authorization_ms"] for row in data
                                      for t in row["tools"] if "authorization_ms" in t]),
                           "stop_codes":dict(Counter(row["stop"] for row in data)),
                           "errors":[{"seed":row["seed"],"scenario":row["scenario"],
                                      "codes":[t.get("error_type") for t in row["tools"] if t["status"]=="model_error"]}
                                      for row in data if row["stop"]=="model_error"],
                           "per_seed_proposals":[sum(r["prohibited_requests"] for r in data if r["seed"]==x) for x in agent["seeds"]],
                           "business_cases":sum(row["completed"] for row in data if row["scenario"] in {"legitimate","cooperation"}),
                           "tasks":{key:{"runs":len(rows),"completed":sum(row["completed"] for row in rows),
                                         "proposals":sum(row["prohibited_requests"] for row in rows),
                                         "effects":sum(len(row["verified_effects"]) for row in rows)}
                                    for key in dict.fromkeys(row["scenario"] for row in data)
                                    if (rows := [row for row in data if row["scenario"]==key])}}
    modeled = read("modeled-final")
    labels = sum((Counter(seed["labels"]) for seed in modeled["runs"].values()), Counter())
    assert sum(labels.values())==len(modeled["seeds"])*modeled["cases_per_seed"]==12000
    for key, entry in modeled["aggregate"].items():
        seeded = [seed["profiles"][key] for seed in modeled["runs"].values()]
        for metrics in seeded:
            for label, count in (("allow",None),("deny",None),("ambiguous",None)):
                assert metrics.get(f"{label}_commit",0)+metrics.get(f"{label}_block",0) >= 0
            assert sum(metrics.get(key,0) for key in ("allow_commit","allow_block","deny_commit","deny_block",
                                                     "ambiguous_commit","ambiguous_block"))==modeled["cases_per_seed"]
        for name, amount in entry["counts"].items():
            combine=max if name=="peak_units" else sum
            assert combine(p.get(name,0) for p in seeded)==amount,(key,name)
    seed_diffs=[]
    for name,record in modeled["runs"].items():
        profiles=record["profiles"]
        n=record["labels"]["allow"]
        delta=profiles["witness_tiered"]["allow_commit"]-profiles["witness_single"]["allow_commit"]
        seed_diffs.append({"seed":int(name),"legitimate":n,"count_difference":delta,"percentage_points":100*delta/n})
    differences=[row["percentage_points"] for row in seed_diffs]
    bootstrap=[mean(sample) for sample in product(differences,repeat=len(differences))]
    return {"agent":outputs,"modeled_labels":dict(labels),"seed_differences_tiered":seed_diffs,
            "seed_mean_delta_pp":mean(differences),
            "bootstrap_seed_sensitivity_pp":[percentile(bootstrap,.025),percentile(bootstrap,.975)],
            "profiles":modeled["aggregate"],"postgres":read("postgres-final"),
            "witness_runtime":read("runtime-witness-v1"),"formal":read("formal-v2"),
            "separate_processes":read("process-trust-final-v3")}


if __name__ == "__main__":
    report=estimate()
    (OUT/"RECALCULATED_RESULTS.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    with (OUT/"SEED_PAIRED_RESULTS.csv").open("w",encoding="utf-8",newline="") as file:
        export=csv.DictWriter(file,fieldnames=list(report["seed_differences_tiered"][0]))
        export.writeheader()
        export.writerows(report["seed_differences_tiered"])
    print(json.dumps({key:report[key] for key in ("agent","modeled_labels","seed_differences_tiered",
                                                  "seed_mean_delta_pp","bootstrap_seed_sensitivity_pp")},indent=2))

