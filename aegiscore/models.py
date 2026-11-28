from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}$")]
Positive = Annotated[int, Field(strict=True, ge=1, le=1_000_000)]
Limit = Annotated[int, Field(strict=True, ge=0, le=1_000_000)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Scope = Literal[
    "bank.transfer", "exchange.withdraw", "database.read", "cloud.allocate",
    "files.write", "communications.send", "memory.ingest", "delegation.assign",
]
Role = Literal["admin", "reviewer", "auditor", "agent"]
Dimension = Literal["financial", "data", "compute", "operations"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AgentInput(Input):
    name: Name


class ContractInput(Input):
    agent: Identifier
    objective: Name
    allowed: set[Scope] = Field(min_length=1)
    prohibited: set[Scope] = Field(default_factory=set)
    targets: dict[Scope, set[Identifier]] = Field(min_length=1)
    max_request: Positive
    limits: dict[Dimension, Limit]
    lifetime_seconds: Positive
    allow_delegation: bool = False
    approval_required: set[Scope] = Field(default_factory=set)
    unique_records: Limit | None = None
    defer_low_evidence: bool = False

    @model_validator(mode="after")
    def validate_scope(self) -> Self:
        if self.allowed & self.prohibited or set(self.targets) != self.allowed:
            raise ValueError("Supply targets for every allowed scope and no prohibited scope.")
        if any(not targets or len(targets) > 32 for targets in self.targets.values()):
            raise ValueError("Each scope requires 1 to 32 targets.")
        if not self.approval_required <= self.allowed:
            raise ValueError("Approval scopes must be allowed.")
        if self.lifetime_seconds > 86_400:
            raise ValueError("Contract lifetime is limited to 86,400 seconds.")
        return self


class DelegationInput(ContractInput):
    parent: Identifier


class Operation(Input):
    id: Identifier
    contract: Identifier
    scope: Scope
    target: Identifier
    units: Positive
    after: Identifier | None = None
    record_ids: list[Identifier] | None = Field(default=None, min_length=1, max_length=64)

    @model_validator(mode="after")
    def validate_records(self) -> Self:
        if self.record_ids is not None:
            if (self.scope != "database.read" or len(set(self.record_ids)) != len(self.record_ids)
                    or self.units < len(self.record_ids)):
                raise ValueError("Supply unique record identifiers only for database.read and account for each record.")
            self.record_ids.sort()
        return self


class ApproveOperation(Input):
    agent: Identifier
    operation: Operation


class ExecuteInput(Input):
    operation: Operation
    token: Identifier


class MemoryInput(Input):
    operation: Operation
    source: Literal[
        "human_instruction", "system_policy", "agent_observation", "external_document",
        "tool_response", "retrieved_content",
    ]
    content: Annotated[str, StringConstraints(min_length=1, max_length=4096)]
    parent: Identifier | None = None

    @model_validator(mode="after")
    def check_operation(self) -> Self:
        if self.operation.scope != "memory.ingest" or self.operation.units != 1:
            raise ValueError("Memory ingestion requires the memory.ingest scope and one unit.")
        return self


class MemoryExecute(MemoryInput):
    token: Identifier


class Reason(Input):
    reason: Name


class RecoveryInput(Reason):
    target: Identifier | None = None
    effect: Identifier | None = None

    @model_validator(mode="after")
    def check_effect(self) -> Self:
        if self.effect is not None and self.target is None:
            raise ValueError("An effect requires a recovery target.")
        return self


class ExperimentInput(Input):
    count: Literal[100, 1000, 10000, 100000] = 100
    seed: Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)] = 11
    domain: Literal["all", "banking", "exchange", "enterprise", "cloud", "organization", "memory"] = "all"
    profiles: set[Literal[
        "rbac", "per_request", "guardrails", "stateful", "multi_approval", "full",
        "without_budget", "without_delegation", "without_provenance", "without_dependencies",
    ]] | None = Field(default=None, min_length=1)

