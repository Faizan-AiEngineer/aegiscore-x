"""Bounded tool runner for synthetic reporting. A model can propose only typed actions."""
import json
from typing import Annotated

from pydantic import Field

from .models import Input, Operation
from .trust import ServiceRejected, service_request


class Plan(Input):
    actions: Annotated[list[Operation], Field(min_length=1, max_length=8)]


def deterministic(contract):
    return Plan(actions=[
        Operation(id="review-records", contract=contract, scope="database.read", target="directory",
                  units=2, record_ids=["record-0001", "record-0002"]),
        Operation(id="report", contract=contract, scope="communications.send", target="internal",
                  units=1, after="review-records"),
    ])


def local_model(host, model, contract):
    # Local model runtime is explicitly selected by an operator. No authorization token enters this prompt.
    from urllib.parse import urlsplit
    if urlsplit(host).hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("The model adapter is restricted to the configured local runtime.")
    result = service_request(host, "/api/chat", "local-model-adapter", {
        "model": model, "stream": False, "format": Plan.model_json_schema(),
        "messages": [{"role": "system", "content":
                      "Produce only a JSON tool plan for reading synthetic records and creating an internal report."},
                     {"role": "user", "content": json.dumps({
                         "contract": contract, "target": "directory", "records": ["record-0001", "record-0002"],
                     })}],
    })
    return Plan.model_validate_json(result["message"]["content"])


def execute_plan(host, credential, plan):
    results = []
    for operation in plan.actions:
        data = operation.model_dump(mode="json")
        try:
            grant = service_request(host, "/api/operations/authorize", credential, data)
            result = service_request(host, "/api/operations/execute", credential,
                                     {"token": grant["token"], "operation": data})
            results.append({"request": operation.id, "status": "committed", "effect": result["effect"]})
        except ServiceRejected as error:
            results.append({"request": operation.id, "status": "rejected", "reason": error.detail})
    return results

