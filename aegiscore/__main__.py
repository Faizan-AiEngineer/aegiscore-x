import argparse
import os
from pathlib import Path

import uvicorn

from .api import create_app
from .kernel import Kernel


def main():
    parser = argparse.ArgumentParser(description="AegisCore X local research profile")
    parser.add_argument("command", choices=("init", "serve", "migrate"))
    parser.add_argument("--directory", type=Path, default=Path(".runtime") / "workspace")
    parser.add_argument("--sqlite", action="store_true", help="Restricted single-host demo")
    parser.add_argument("--trust", type=Path)
    parser.add_argument("--experimental-evidence", action="store_true")
    parser.add_argument("--model-url", default=os.environ.get("AEGIS_LOCAL_MODEL_URL"))
    parser.add_argument("--resource-only", action="store_true")
    parser.add_argument("--containment-only", action="store_true")
    parser.add_argument("--port", type=int, default=8042)
    args = parser.parse_args()
    location = args.directory.resolve()
    dsn = None if args.sqlite else os.environ.get("AEGIS_DATABASE_URL")
    if args.command == "migrate":
        if not dsn:
            parser.error("Set AEGIS_DATABASE_URL for PostgreSQL migrations.")
        from .postgres import PostgresStore
        PostgresStore(dsn).close()
        print("PostgreSQL migrations applied.")
    elif args.command == "init":
        credentials = location / "operator-access.json"
        from .trust import Trust
        kernel = Kernel(location, dsn=dsn, trust=Trust(args.trust) if args.trust else None,
                        experimental_evidence=args.experimental_evidence)
        try:
            created = kernel.bootstrap(credentials)
        finally:
            kernel.close()
        if created:
            print(f"Local operator credentials written to {credentials}")
        else:
            print(f"Workspace already initialized at {location}")
    else:
        uvicorn.run(create_app(location, dsn=dsn, trust_path=args.trust, resource_only=args.resource_only, containment_only=args.containment_only,
                               experimental_evidence=args.experimental_evidence, model_url=args.model_url), host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()

