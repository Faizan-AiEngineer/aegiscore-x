"""Local secret-pattern check for tracked and nonignored text source."""
import json
import re
import subprocess
from pathlib import Path

PATTERNS = {
    "private-key-header": re.compile(r"-{5}BEGIN ([A-Z0-9]+ )?PRIVATE KEY-{5}"),
    "github-token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{30,})\b"),
    "aws-access-key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "inline-credential": re.compile(
        r"(?i)\b(?:password|api_key|credential|client_secret)\s*[:=]\s*['\"][A-Za-z0-9_-]{24,}['\"]"
    ),
    "embedded-bearer": re.compile(r"(?i)\bBearer [A-Za-z0-9_-]{32,}"),
}
TEXT = {".py", ".js", ".ts", ".tsx", ".conf", ".sql", ".example", ".css", ".html", ".md", ".json", ".txt", ".toml", ".ps1", ".yaml", ".yml"}


def main():
    names = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"])
    findings = []
    scanned = 0
    for name in sorted(set(names.decode("utf-8").split("\0")) - {""}):
        path = Path(name)
        if path.name == "operator-access.json":
            findings.append({"file": name, "pattern": "exposed-runtime-credential-file"})
        if path.suffix not in TEXT or not path.is_file():
            continue
        scanned += 1
        for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for label, expression in PATTERNS.items():
                if expression.search(line):
                    findings.append({"file": name, "line": index, "pattern": label})
    print(json.dumps({"method": "local source patterns", "text_files": scanned, "findings": findings}, indent=2))
    return bool(findings)


if __name__ == "__main__":
    raise SystemExit(main())

