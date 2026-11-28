"""Account for every preserved v0.1 case and reproduce each recorded decision count."""
import argparse
import gzip
import json
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

from aegiscore.research import PROFILES, workload


def reconcile(corpus, historical):
    generators = {seed: enumerate(workload(100_000, seed), 1) for seed in (101, 211, 307)}
    per_seed = defaultdict(Counter)
    profiles = defaultdict(Counter)
    categories = Counter()
    counterfactual = Counter()
    with gzip.open(corpus, "rt", encoding="utf-8") as source:
        for raw in source:
            item = json.loads(raw)
            seed, ordinal = item["seed"], item["case"]
            index, expected = next(generators[seed])
            assert ordinal == index and item == {"seed": seed, "case": index, **asdict(expected)}
            label = item["label"]
            categories[label] += 1
            per_seed[seed][label] += 1
            for name, required in PROFILES.items():
                decision = "commit" if all(item["checks"][key] for key in required) else "block"
                for size in (1_000, 10_000, 100_000):
                    if ordinal <= size:
                        profiles[seed, size, name][f"{label}_{decision}"] += 1
            if label == "allow":
                missing = sorted(key for key in PROFILES["full"] if not item["checks"][key])
                if missing:
                    counterfactual["+".join(missing)] += 1
    assert all(next(generator, None) is None for generator in generators.values())
    recorded = json.loads(historical.read_text(encoding="utf-8"))
    for run in recorded["evaluations"]:
        for name, results in run["results"].items():
            assert profiles[run["seed"], run["count"], name] == Counter(results["counts"])
    full = sum((profiles[s, 100_000, "full"] for s in generators), Counter())
    return {"rows": sum(categories.values()), "unique_seed_ordinals": sum(categories.values()),
            "unknown_or_unclassified": 0, "labels": dict(categories), "per_seed": dict(per_seed),
            "full": dict(full), "legitimate_blocking_predicates": dict(counterfactual),
            "recorded_profiles_reproduced": len(profiles)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = reconcile(Path("research/datasets/evaluation.jsonl.gz"), Path("research/results/final-v4.json"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

