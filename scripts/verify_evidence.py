"""Verify an exported evidence chain against an independently held Ed25519 key."""
import argparse
import json
import sqlite3
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from aegiscore.analysis import reconstruct
from aegiscore.evidence import Ledger


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--public-key", required=True, help="Pinned hex Ed25519 public key")
    parser.add_argument("--sqlite", action="store_true", help="Read the surviving evidence database directly")
    parser.add_argument("--anchor", type=Path, help="Earlier trusted export containing a checkpoint")
    parser.add_argument("--agent", help="Reconstruct one agent timeline")
    args = parser.parse_args()
    public = Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public_key))
    try:
        export = Ledger.read_export(args.export) if args.sqlite else json.loads(args.export.read_text(encoding="utf-8"))
        anchor = None
        if args.anchor:
            checkpoint = json.loads(args.anchor.read_text(encoding="utf-8"))
            if not Ledger.verify(checkpoint, public)["valid"]:
                parser.error("The anchor could not be verified with the pinned key.")
            anchor = checkpoint["checkpoint"]["head"]
        result = reconstruct(export, public, args.agent, anchored_head=anchor)
        print(json.dumps(result if args.agent else result["integrity"], indent=2))
        return 0 if result["integrity"]["valid"] else 1
    except (KeyError, IndexError, TypeError, ValueError, OSError, sqlite3.Error) as exc:
        parser.error(f"Unable to verify the supplied files: {exc}")


if __name__ == "__main__":
    raise SystemExit(main())

