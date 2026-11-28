"""Enumerate minimum trust cuts under declared synthetic credential ownership."""
import json
from itertools import combinations


def minimum(custody, required):
    domains = sorted(set.union(*custody.values()))
    for size in range(1, len(domains) + 1):
        found = [group for group in combinations(domains, size)
                 if sum(bool(set(group) & owners) for owners in custody.values()) >= required]
        if found:
            return {"size": size, "cuts": found}
    raise ValueError("No modeled cut")


def results():
    authority = {name: {f"{name}-owner"} for name in ("identity", "policy", "budget", "profile", "evidence")}
    witnesses = {name: {f"witness-{name}-owner"} for name in ("a", "b", "c")}
    return {
        "scope": "Ability to supply cryptographic proofs under assumed domain ownership, excluding database and resource bypass",
        "all_authority_signatures_independent": minimum(authority, 5),
        "all_authority_signatures_shared_host": minimum({k: v | {"runtime-host"} for k, v in authority.items()}, 5),
        "two_witness_acknowledgements_independent": minimum(witnesses, 2),
        "two_witness_acknowledgements_shared_admin": minimum({k: v | {"shared-admin"} for k, v in witnesses.items()}, 2),
    }


if __name__ == "__main__":
    print(json.dumps(results(), indent=2))

