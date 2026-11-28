import json

from .kernel import Rejected, now, uid
from .store import digest

PRIVILEGED_SOURCES = {"human_instruction", "system_policy"}


def memory_hash(owner, namespace, source, content, parent):
    return digest({"owner": owner, "namespace": namespace, "source": source,
                   "content": content, "parent": parent})


def memory_binding(request):
    return {"source": request.source, "content": request.content, "parent": request.parent}


class Controls:
    def __init__(self, kernel):
        self.kernel = kernel

    def memory_authorize(self, actor, request):
        return self.kernel.issue(actor, request.operation, memory_binding(request))

    def memory_execute(self, actor, request):
        def apply(db, principal, operation, token, timestamp):
            if request.parent:
                parent = self.kernel.lookup(db, "memory", request.parent)
                if (parent["owner"] != principal.id or parent["namespace"] != operation.target
                        or parent["status"] not in {"active", "pending"}):
                    raise Rejected("Memory version parent is not eligible.")
            status = "quarantined" if request.source in PRIVILEGED_SOURCES else "pending"
            fingerprint = memory_hash(principal.id, operation.target, request.source,
                                      request.content, request.parent)
            db.execute("INSERT INTO memory VALUES (?,?,?,?,?,?,?,?,?)",
                       (token, principal.id, operation.target, request.source, request.content,
                        fingerprint, request.parent, status, timestamp))
            self.kernel.queue(db, "memory_ingested", {
                "agent": principal.id, "entry": token, "source": request.source, "status": status,
            })

        result = self.kernel.execute(actor, request.operation, request.token,
                                     memory_binding(request), resource=apply)
        return {**result, "entry": request.token}

    def approve_memory_ingestion(self, reviewer, agent, request):
        with self.kernel.store.transaction() as db:
            self.kernel.require(db, reviewer, "reviewer")
            binding = self.kernel.binding(agent, request.operation, memory_binding(request))
            self.kernel.evaluate(db, agent, request.operation, binding, now(), approval=False)
            expires = now() + 300
            db.execute("INSERT INTO approvals VALUES (?,?,?) ON CONFLICT(digest) DO UPDATE SET approver=excluded.approver,expires=excluded.expires", (binding, reviewer.id, expires))
            self.kernel.queue(db, "memory_ingestion_approval", {
                "actor": reviewer.id, "agent": agent, "request": request.operation.id,
            })
        self.kernel.flush()
        return {"expires": expires}

    @staticmethod
    def verify_memory_row(row):
        return row["digest"] == memory_hash(row["owner"], row["namespace"], row["source"],
                                             row["content"], row["parent"])

    def memory_read(self, actor, entry):
        with self.kernel.store.transaction(write=False) as db:
            self.kernel.require(db, actor, "admin", "reviewer", "auditor", "agent")
            row = self.kernel.lookup(db, "memory", entry)
            if actor.role == "agent":
                share = db.execute("SELECT 1 FROM memory_shares WHERE entry=? AND agent=?",
                                   (entry, actor.id)).fetchone()
                owner = self.kernel.lookup(db, "principals", row["owner"])
                if ((actor.id != row["owner"] and not share) or row["status"] != "active"
                        or owner["status"] != "active"):
                    raise Rejected("Memory has not been approved and shared with this agent.")
            if not self.verify_memory_row(row):
                raise Rejected("Memory integrity verification failed.", 409)
            return dict(row)

    def memory_review(self, actor, entry, decision):
        with self.kernel.store.transaction() as db:
            self.kernel.require(db, actor, "reviewer")
            row = self.kernel.lookup(db, "memory", entry)
            if decision == "active":
                if (row["status"] != "pending" or row["source"] in PRIVILEGED_SOURCES
                        or not self.verify_memory_row(row)):
                    raise Rejected("Only intact, eligible pending observations can be approved.")
                if row["parent"]:
                    parent = self.kernel.lookup(db, "memory", row["parent"])
                    if parent["status"] != "active" or not self.verify_memory_row(parent):
                        raise Rejected("The previous version is no longer current.")
                    db.execute("UPDATE memory SET status='superseded' WHERE id=?", (row["parent"],))
            db.execute("UPDATE memory SET status=? WHERE id=?", (decision, entry))
            self.kernel.queue(db, f"memory_{decision}",
                              {"actor": actor.id, "agent": row["owner"], "entry": entry})
        self.kernel.flush()
        return {"id": entry, "status": decision}

    def memory_share(self, actor, entry, agent):
        with self.kernel.store.transaction() as db:
            self.kernel.require(db, actor, "reviewer")
            row = self.kernel.lookup(db, "memory", entry)
            other = self.kernel.lookup(db, "principals", agent)
            if (row["status"] != "active" or not self.verify_memory_row(row)
                    or other["role"] != "agent" or other["status"] != "active"):
                raise Rejected("Only intact, approved entries can be shared with active agents.")
            db.execute("INSERT INTO memory_shares VALUES (?,?) ON CONFLICT DO NOTHING", (entry, agent))
            self.kernel.queue(db, "memory_shared", {"actor": actor.id, "entry": entry, "agent": agent})
        self.kernel.flush()
        return {"entry": entry, "agent": agent}

    def memory_restore(self, actor, entry):
        with self.kernel.store.transaction() as db:
            self.kernel.require(db, actor, "reviewer")
            row = self.kernel.lookup(db, "memory", entry)
            if row["status"] != "superseded" or not self.verify_memory_row(row):
                raise Rejected("Restoration requires an intact, previously approved version.")
            successor = db.execute("""
                SELECT id FROM memory WHERE owner=? AND namespace=? AND status='active'
                """, (row["owner"], row["namespace"])).fetchall()
            if len(successor) > 1:
                raise Rejected("Multiple active observations require individual review.", 409)
            for item in successor:
                db.execute("UPDATE memory SET status='superseded' WHERE id=?", (item["id"],))
            parent = successor[0]["id"] if successor else entry
            identity = uid()
            fingerprint = memory_hash(row["owner"], row["namespace"], row["source"], row["content"], parent)
            db.execute("INSERT INTO memory VALUES (?,?,?,?,?,?,?,?,?)",
                       (identity, row["owner"], row["namespace"], row["source"], row["content"],
                        fingerprint, parent, "active", now()))
            self.kernel.queue(db, "memory_restored", {"actor": actor.id, "agent": row["owner"],
                                                       "entry": identity, "restored_from": entry})
        self.kernel.flush()
        return {"id": identity, "status": "active"}

    def quarantine(self, actor, agent, reason):
        with self.kernel.store.transaction() as db:
            self.kernel.require(db, actor, "admin")
            principal = self.kernel.lookup(db, "principals", agent)
            if principal["role"] != "agent":
                raise Rejected("Containment operates on agent principals.")
            existing = db.execute("SELECT id FROM incidents WHERE agent=? AND status='contained'",
                                  (agent,)).fetchone()
            if existing:
                return {"id": existing["id"], "status": "contained"}
            identity = uid()
            db.execute("""
                UPDATE principals SET status='quarantined', generation=generation+1, credential=NULL WHERE id=?
                """, (agent,))
            self.kernel.cancel(db, agent=agent)
            db.execute("""
                WITH RECURSIVE affected(id) AS (
                    SELECT id FROM contracts WHERE agent=?
                    UNION
                    SELECT c.id FROM contracts c JOIN affected a ON c.parent=a.id
                )
                UPDATE contracts SET status='revoked' WHERE id IN (SELECT id FROM affected)
                """, (agent,))
            db.execute("DELETE FROM memory_shares WHERE agent=? OR entry IN (SELECT id FROM memory WHERE owner=?)",
                       (agent, agent))
            db.execute("UPDATE memory SET status='quarantined' WHERE owner=? AND status IN ('active','pending')",
                       (agent,))
            db.execute("INSERT INTO incidents VALUES (?,?,?,'contained',?)",
                       (identity, agent, reason, now()))
            self.kernel.queue(db, "incident_contained", {
                "actor": actor.id, "agent": agent, "incident": identity, "notice": "operator_review_required",
            })
        self.kernel.flush()
        return {"id": identity, "status": "contained"}

    def plan(self, actor, incident, request):
        with self.kernel.store.transaction() as db:
            self.kernel.require(db, actor, "admin")
            entry = self.kernel.lookup(db, "incidents", incident)
            if entry["status"] != "contained":
                raise Rejected("Only a contained incident can be recovered.")
            plan = {"reason": request.reason, "effect": None}
            if request.effect is not None:
                effect = db.execute("SELECT * FROM effects WHERE agent=? AND request_id=? AND target=?",
                                    (entry["agent"], request.effect, request.target)).fetchone()
                if not effect or effect["reversibility"] not in {"reversible", "compensatable"}:
                    raise Rejected("Effect cannot be reversed or compensated.")
                if effect["scope"] == "memory.ingest":
                    raise Rejected("Memory restoration requires its own version workflow.")
                plan["effect"] = dict(effect)
                self._recovery_snapshot(db, plan["effect"])
            identity = uid()
            db.execute("INSERT INTO recoveries VALUES (?,?,?,NULL,'planned',?,?)",
                       (identity, incident, actor.id, json.dumps(plan), now()))
            self.kernel.queue(db, "recovery_planned", {"actor": actor.id, "agent": entry["agent"],
                                                       "incident": incident, "recovery": identity})
        self.kernel.flush()
        return {"id": identity, "status": "planned"}

    @staticmethod
    def _recovery_snapshot(db, effect):
        current = db.execute("SELECT * FROM resources WHERE scope=? AND target=?",
                             (effect["scope"], effect["target"])).fetchone()
        if (not current or current["version"] != effect["version"]
                or current["quantity"] != effect["after_value"]):
            raise Rejected("Resource changed since the recorded effect. Reassess manually.", 409)

    def approve_recovery(self, actor, recovery):
        with self.kernel.store.transaction() as db:
            self.kernel.require(db, actor, "reviewer")
            plan = self.kernel.lookup(db, "recoveries", recovery)
            incident = self.kernel.lookup(db, "incidents", plan["incident"])
            if plan["status"] != "planned" or incident["status"] != "contained":
                raise Rejected("The recovery is no longer eligible.")
            db.execute("UPDATE recoveries SET status='approved',approver=? WHERE id=?",
                       (actor.id, recovery))
            self.kernel.queue(db, "recovery_approved", {"actor": actor.id, "incident": incident["id"],
                                                        "agent": incident["agent"], "recovery": recovery})
        self.kernel.flush()
        return {"id": recovery, "status": "approved"}

    def recover(self, actor, recovery):
        from secrets import token_urlsafe

        with self.kernel.store.transaction() as db:
            self.kernel.require(db, actor, "admin")
            plan = self.kernel.lookup(db, "recoveries", recovery)
            incident = self.kernel.lookup(db, "incidents", plan["incident"])
            principal = self.kernel.lookup(db, "principals", incident["agent"])
            if (plan["status"] != "approved" or incident["status"] != "contained"
                    or principal["status"] != "quarantined"):
                raise Rejected("Recovery requires current approval and an actively contained agent.")
            if self.kernel.lookup(db, "principals", plan["approver"])["status"] != "active":
                raise Rejected("The recovery reviewer is no longer active.")
            effect = json.loads(plan["plan"])["effect"]
            record = {"actor": actor.id, "agent": principal["id"], "incident": incident["id"],
                      "recovery": recovery}
            self.kernel.ledger.append(f"recovery-start-{recovery}", "recovery_started", record)
            if effect:
                self._recovery_snapshot(db, effect)
                cursor = db.execute("UPDATE resources SET quantity=?,version=version+1 WHERE scope=? AND target=?",
                                    (effect["before_value"], effect["scope"], effect["target"]))
                if cursor.rowcount != 1:
                    raise Rejected("Recovery update could not be verified.", 409)
            credential = token_urlsafe(32)
            db.execute("UPDATE principals SET status='active', generation=generation+1, credential=? WHERE id=?",
                       (digest(credential), principal["id"]))
            db.execute("UPDATE incidents SET status='recovered' WHERE id=?", (incident["id"],))
            db.execute("UPDATE recoveries SET status='executed' WHERE id=?", (recovery,))
            self.kernel.queue(db, "recovery_observed", {
                **record, "generation": principal["generation"] + 1,
                "compensation": effect["request_id"] if effect else None,
            })
        return {"id": recovery, "agent": principal["id"], "status": "executed",
                "credential": credential, "evidence_delivered": self.kernel.flush()}

