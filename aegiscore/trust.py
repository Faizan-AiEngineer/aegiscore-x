"""Authenticated, pinned proof and evidence clients for isolated loopback roles."""
import json
from hashlib import sha256
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .evidence import AUTHORITIES, Ledger, ProofSet, signature_valid
from .store import canonical, digest


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ServiceRejected(RuntimeError):
    def __init__(self, status: int, detail: str):
        self.status, self.detail = status, detail
        super().__init__(detail)


def service_request(url, path, key, body=None, *, bearer=None, timeout=8):
    parts = urlsplit(url)
    if (parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password
            or parts.query or parts.fragment or parts.path not in {"", "/"}
            or (parts.scheme == "http" and parts.hostname not in {"127.0.0.1", "localhost", "::1"})):
        raise RuntimeError("Internal service URL must be loopback HTTP or HTTPS.")
    headers = {"Authorization": "Bearer " + (bearer or key)}
    if bearer:
        headers["X-Aegis-Service"] = key
    if body is not None:
        headers["Content-Type"] = "application/json"
    opener = build_opener(ProxyHandler({}), NoRedirect())
    request = Request(url.rstrip("/") + path, None if body is None else canonical(body), headers=headers)
    try:
        with opener.open(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as failure:
        with failure:
            if failure.code in {401, 403, 404, 409, 422, 503}:
                try:
                    details = json.load(failure).get("detail", "Service rejected the request.")
                except (ValueError, AttributeError):
                    details = "The required service could not complete the request."
                raise ServiceRejected(failure.code, details if isinstance(details, str) else "Invalid service request.") from None
            raise RuntimeError("Required service returned an unexpected response.") from None
    except (URLError, OSError, ValueError):
        raise RuntimeError("Required service is unavailable.") from None


class RemoteWitness:
    def __init__(self, endpoint, public):
        self.endpoint = endpoint
        self.public = public

    def append(self, event_id, kind, details):
        event = service_request(self.endpoint["url"], "/events", self.endpoint["events_access"],
                                {"id": event_id, "kind": kind, "details": details}, timeout=1)
        record = event["body"]
        if (record["id"] != event_id or record["kind"] != kind or record["details"] != details
                or digest(record) != event["hash"]
                or not signature_valid(self.public, canonical(record), event["signature"])):
            raise RuntimeError("Evidence witness acknowledgement failed validation.")
        return event

    def export(self):
        archive = service_request(self.endpoint["url"], "/events", self.endpoint["events_access"], timeout=2)
        if not Ledger.verify(archive, self.public)["valid"]:
            raise RuntimeError("Evidence witness returned an invalid archive.")
        return archive


class Trust:
    def __init__(self, path: Path):
        self.settings = json.loads(path.read_text(encoding="utf-8"))
        self.authorities = self.settings["authorities"]
        if set(self.authorities) != set(AUTHORITIES):
            raise ValueError("Configure exactly the required authorities.")
        public = {
            role: Ed25519PublicKey.from_public_bytes(bytes.fromhex(item["public"]))
            for role, item in self.authorities.items()
        }
        self.verifier = ProofSet(public)
        self.ledger = RemoteWitness(self.authorities["evidence"],
                                    Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.settings["ledger_public"])))
        self.resource = self.settings.get("resource")
        self.containment = self.settings.get("containment")

    def key_ids(self):
        return {role: sha256(key.public_bytes_raw()).hexdigest() for role, key in self.verifier.public.items()}

    def sign(self, envelope, operation, extra, credential):
        proofs = {}
        for role, item in self.authorities.items():
            proofs[role] = service_request(item["url"], "/proof", item["access"], {
                "envelope": envelope, "operation": operation, "extra": extra,
                "agent_credential": credential if role == "identity" else None,
            }, timeout=1.5)["signature"]
        if not self.verifier.verify(envelope, proofs):
            raise RuntimeError("Authority signatures failed their pinned verification.")
        return proofs

    def status(self):
        states = {}
        for name, item in self.authorities.items():
            try:
                result = service_request(item["url"], "/health", item["access"], timeout=.7)
                states[name] = "reachable" if result == {"role": name, "public": item["public"]} else "key mismatch"
            except RuntimeError:
                states[name] = "unavailable"
        return states

