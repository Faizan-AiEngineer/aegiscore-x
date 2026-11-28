"""Build or verify the scoped AegisCore X publication artifact inventory."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE_NAME = "AegisCore_X_v0.3.0_Research_Artifact.zip"
APPROVED_MANUSCRIPT = "manuscript/final/Faizan_Akhtar_AegisCore_X_2026.pdf"
INCLUDE = {
    "configuration": [".gitattributes", ".gitignore", "CITATION.cff", "LICENSE", "LICENSES.md", "LICENSES/*.txt", "pyproject.toml", "requirements*.txt", "release/THIRD_PARTY_NOTICES.md"],
    "protocol": ["README.md", "ARCHITECTURE.md", "SECURITY.md", "THREAT_MODEL.md",
                 "docs/INSTALLATION.md", "docs/DATA_DICTIONARY.md", "docs/research/*.md",
                 "docs/phase2/*.md", "docs/phase3/*.md", "manuscript/artifacts/README.md",
                 "manuscript/publication/AI_ASSISTANCE_DISCLOSURE.md"],
    "experiment code": ["aegiscore/*.py", "aegiscore/migrations/*.sql", "formal_models/*.py",
                        "scripts/*.py", "scripts/*.ps1", "tests/*.py", "manuscript/artifacts/build_archive.py"],
    "optional interface source": ["frontend/index.html", "frontend/assets/*", "frontend/react/*.json",
                                  "frontend/react/*.html", "frontend/react/*.ts", "frontend/react/*.js",
                                  "frontend/react/src/*"],
    "archived evidence": ["research/datasets/*", "research/results/*.*", "research/results/phase2/*.*",
                          "research/results/phase3/*.*", "screenshots/phase3/verification.json"],
    "publication analysis": ["manuscript/validation/*.py", "manuscript/validation/*.csv",
                             "manuscript/validation/*.json", "manuscript/validation/*.md",
                             "manuscript/validation/reference_sources.tsv"],
    "paper source": [APPROVED_MANUSCRIPT,
                     "manuscript/final/Faizan_Akhtar_AegisCore_X_2026.md",
                     "manuscript/final/Faizan_Akhtar_AegisCore_X_2026.tex", "manuscript/final/references.bib",
                     "manuscript/final/figures/*.pdf", "manuscript/final/figures/*.png",
                     "manuscript/final/tables/*.csv"],
}
LOCAL_HANDOVERS = {"docs/phase2/FINAL_HANDOVER.md", "docs/phase3/FINAL_HANDOVER.md"}
BLOCKED_EXTENSIONS = {".gguf", ".key", ".pem", ".db", ".sqlite3", ".exe", ".log"}
SECRET_MARKERS = (
    rb"-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----",
    rb"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{30,})\b",
    rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    rb"(?i)\bBearer [A-Za-z0-9_-]{32,}",
    rb"(?i)postgres(?:ql)?://[^/\s:@]+:[^/\s@]+@",
)
WINDOWS_USER_PATH = re.compile(rb"(?i)\b[A-Z]:[\\/]+Users[\\/]+[^\\/\s\"']+")


LICENSE_TEXTS = {
    "LICENSE": "MIT license text",
    "LICENSES/CC-BY-4.0.txt": "Creative Commons license text (CC0-1.0)",
    "LICENSES/Bitstream-Vera.txt": "Upstream Bitstream Vera notice",
    "LICENSES/AMSFonts-OFL-1.1.txt": "Upstream AMS Fonts OFL-1.1 notice",
    "LICENSES/Latin-Modern-GUST-Font-License.txt": "Upstream GUST Font License notice",
    "LICENSES/LPPL-1.3c.txt": "Upstream LPPL-1.3c text (verbatim distribution permitted)",
}


def license_for(name, category):
    if name in LICENSE_TEXTS:
        return LICENSE_TEXTS[name]
    if name == APPROVED_MANUSCRIPT:
        return "CC-BY-4.0 manuscript; Bitstream Vera, GUST Font License, and OFL-1.1 embedded fonts"
    if category == "paper source" and name.endswith(".pdf"):
        return "CC-BY-4.0 artwork; Bitstream Vera embedded fonts"
    if category in {"archived evidence", "paper source"}:
        return "CC-BY-4.0"
    if name.endswith(("/RECALCULATED_RESULTS.json", "/SEED_PAIRED_RESULTS.csv")):
        return "CC-BY-4.0"
    return "MIT"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def put(archive, name, data):
    entry = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
    entry.compress_type = ZIP_STORED if name == APPROVED_MANUSCRIPT else ZIP_DEFLATED
    archive.writestr(entry, data, compresslevel=9)


def require_clean(name, data):
    suffix = Path(name).suffix
    if suffix in BLOCKED_EXTENSIONS or Path(name).name in {"operator-access.json", "postgres-access.json"}:
        raise ValueError(f"Blocked artifact file {name}")
    if suffix in {".gz", ".png", ".pdf"}:
        return
    if any(re.search(pattern, data) for pattern in SECRET_MARKERS):
        raise ValueError(f"Possible credential in {name}")
    if WINDOWS_USER_PATH.search(data):
        raise ValueError(f"Personal machine path in {name}")


def build(destination=HERE):
    files = {}
    for category, patterns in INCLUDE.items():
        for pattern in patterns:
            for path in ROOT.glob(pattern):
                if path.is_file():
                    name = path.relative_to(ROOT).as_posix()
                    if name not in LOCAL_HANDOVERS:
                        files[name] = category
    destination.mkdir(parents=True, exist_ok=True)
    archive_path = destination / ARCHIVE_NAME
    manifest = io.StringIO(newline="")
    writer = csv.writer(manifest, lineterminator="\n")
    writer.writerow(["path", "category", "bytes", "sha256", "license"])
    hashes = []
    with ZipFile(archive_path, "w") as out:
        for name, category in sorted(files.items()):
            data = (ROOT / name).read_bytes()
            require_clean(name, data)
            checksum = digest(data)
            writer.writerow([name, category, len(data), checksum, license_for(name, category)])
            hashes.append(f"{checksum}  {name}\n")
            put(out, name, data)
        manifest_bytes = manifest.getvalue().encode("utf-8")
        put(out, "MANIFEST.csv", manifest_bytes)
        hashes.append(f"{digest(manifest_bytes)}  MANIFEST.csv\n")
        put(out, "SHA256SUMS", "".join(hashes).encode("utf-8"))
    (destination / "MANIFEST.csv").write_bytes(manifest_bytes)
    (destination / "SHA256SUMS").write_text(f"{digest(archive_path.read_bytes())}  {ARCHIVE_NAME}\n"
                                   + "".join(hashes), encoding="utf-8", newline="\n")
    verify(destination)


def verify(destination=HERE):
    archive_path = destination / ARCHIVE_NAME
    checksum = (destination / "SHA256SUMS").read_text(encoding="utf-8").splitlines()[0].split("  ")[0]
    if digest(archive_path.read_bytes()) != checksum:
        raise ValueError("Archive checksum differs")
    with ZipFile(archive_path) as archive:
        names = archive.namelist()
        hashes = dict((name, value) for value, name in
                      (line.split("  ", 1) for line in archive.read("SHA256SUMS").decode().splitlines()))
        if len(set(names)) != len(names) or set(names) != set(hashes) | {"SHA256SUMS"}:
            raise ValueError("Archive membership differs")
        if any(digest(archive.read(name)) != expected for name, expected in hashes.items()):
            raise ValueError("A payload checksum differs")
        if archive.read("MANIFEST.csv") != (destination / "MANIFEST.csv").read_bytes():
            raise ValueError("Manifest differs")
    print(f"Verified {len(hashes)-1} payload files, internal manifest and archive SHA-256")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()
    verify(args.output_dir) if args.verify else build(args.output_dir)

