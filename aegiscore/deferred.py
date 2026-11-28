"""Bounded experimental journal for scope-reviewed low-impact evidence obligations."""
import json
from sqlite3 import OperationalError
from typing import Any

from .evidence import signature_valid
from .store import canonical

COUNT_CAP = 4
UNIT_CAP = 8
AGE_LIMIT = 30
TRANSIENT = (OperationalError, OSError)
WitnessEvent = tuple[str, str, dict[str, Any]]


class DeferralDenied(RuntimeError):
    pass


def tier(operation):
    if (operation.scope == "database.read" and operation.target == "directory"
            and operation.record_ids and operation.units <= 4):
        return 1
    if operation.scope in {"cloud.allocate", "communications.send", "memory.ingest", "files.write"}:
        return 2
    return 3


class Journal:
    def __init__(self, signer):
        self.signer = signer
        self.public = signer.public_key()

    @staticmethod
    def eligible(operation, chain):
        return tier(operation) == 1 and all(
            json.loads(row["spec"]).get("defer_low_evidence", False) for row in chain
        )

    def _signed(self, body):
        packed = canonical(body)
        return packed.decode(), self.signer.sign(packed).hex()

    def read(self, row):
        body = json.loads(row["body"])
        if (body["token"] != row["token"] or body["units"] != row["units"]
                or body["deadline"] != row["deadline"] or body["state"] != row["state"]
                or not signature_valid(self.public, canonical(body), row["signature"])):
            raise DeferralDenied("Deferred journal signature or binding is invalid.")
        return body

    def reserve(self, db, token, units, now, events: list[WitnessEvent]):
        self.clear_unused(db, now)
        live = db.execute("""
            SELECT * FROM deferred_evidence WHERE state IN ('reserved','pending','escalated')
        """).fetchall()
        if any(self.read(row)["deadline"] <= now or row["state"] == "escalated" for row in live):
            raise DeferralDenied("Deferred witness deadline exceeded. Further deferral is restricted.")
        if len(live) >= COUNT_CAP or units + sum(row["units"] for row in live) > UNIT_CAP:
            raise DeferralDenied("Deferred witness exposure cap reached.")
        body = {"token": token, "units": units, "opened": now, "deadline": now + AGE_LIMIT,
                "state": "reserved", "events": events}
        blob, signature = self._signed(body)
        db.execute("INSERT INTO deferred_evidence VALUES (?,?,?,'reserved',?, ?, 0, 0)",
                   (token, units, body["deadline"], blob, signature))

    def pending(self, db, token, now):
        row = db.execute("SELECT * FROM deferred_evidence WHERE token=?", (token,)).fetchone()
        if row is None:
            raise DeferralDenied("Required deferred authorization receipt is absent.")
        body = self.read(row)
        if row["state"] != "reserved" or row["deadline"] <= now:
            raise DeferralDenied("Deferred authorization is no longer current.")
        return body

    def _update(self, db, body, status):
        body["state"] = status
        blob, signature = self._signed(body)
        db.execute("UPDATE deferred_evidence SET state=?,body=?,signature=? WHERE token=?",
                   (status, blob, signature, body["token"]))

    def stage_start(self, db, token, now, event: WitnessEvent):
        body = self.pending(db, token, now)
        if len(body["events"]) != 2:
            raise DeferralDenied("Deferred execution stage is inconsistent.")
        body["events"].append(event)
        self._update(db, body, "reserved")

    def complete(self, db, token, now, outcome: WitnessEvent):
        body = self.pending(db, token, now)
        if len(body["events"]) != 3:
            raise DeferralDenied("Deferred execution start receipt is absent.")
        body["events"].append(outcome)
        self._update(db, body, "pending")

    def clear_unused(self, db, now):
        unused = db.execute("""
            SELECT e.* FROM deferred_evidence e JOIN reservations r ON r.id=e.token
            WHERE e.state='reserved' AND
            (r.status IN ('cancelled','expired') OR r.expires<=? OR e.deadline<=?)
        """, (now, now)).fetchall()
        for row in unused:
            self._update(db, self.read(row), "abandoned")

    def reconcile(self, db, ledger, now):
        self.clear_unused(db, now)
        delivered = 0
        rows = db.execute("""
            SELECT * FROM deferred_evidence WHERE state IN ('pending','escalated') ORDER BY deadline,token
        """).fetchall()
        for row in rows:
            body = self.read(row)
            if row["deadline"] <= now and row["state"] != "escalated":
                self._update(db, body, "escalated")
            if row["next_retry"] > now:
                continue
            try:
                for event in body["events"]:
                    ledger.append(*event)
            except TRANSIENT:
                attempts = row["attempts"] + 1
                db.execute("UPDATE deferred_evidence SET attempts=?,next_retry=? WHERE token=?",
                           (attempts, now + min(2 ** min(attempts, 4), 15), row["token"]))
                continue
            except RuntimeError:
                self._update(db, body, "escalated")
                db.execute("UPDATE deferred_evidence SET next_retry=? WHERE token=?", (now + 15, row["token"]))
                continue
            self._update(db, body, "reconciled")
            delivered += 1
        return delivered

    def status(self, db, now):
        rows = []
        for row in db.execute("""
            SELECT * FROM deferred_evidence WHERE state!='abandoned' ORDER BY CASE WHEN state IN ('reserved','pending','escalated') THEN 0 ELSE 1 END,deadline DESC,token LIMIT 100
        """):
            body = self.read(row)
            rows.append({"token": row["token"], "status": row["state"], "units": row["units"],
                         "age_seconds": max(0, now - body["opened"]), "deadline": row["deadline"],
                         "retry_at": row["next_retry"], "attempts": row["attempts"],
                         "signature": row["signature"]})
        pending = [row for row in rows if row["status"] in {"reserved", "pending", "escalated"}]
        return {"mode": "experimental-tiered", "pending": len(pending), "units": sum(row["units"] for row in pending),
                "restricted": any(row["status"] == "escalated" or row["deadline"] <= now for row in pending),
                "count_limit": COUNT_CAP, "unit_limit": UNIT_CAP, "age_limit": AGE_LIMIT, "receipts": rows}

