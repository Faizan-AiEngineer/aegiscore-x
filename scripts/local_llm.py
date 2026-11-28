"""Launch the pinned portable CPU model on loopback for research."""
import argparse
import hashlib
import subprocess
from pathlib import Path

from aegiscore.playground import MODEL_CONTEXT

MODEL = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
MODEL_HASH = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
CONTEXT = MODEL_CONTEXT


def model_command(root, port):
    location = root / MODEL
    with location.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != MODEL_HASH:
            raise RuntimeError("Local model checksum mismatch.")
    return [root / "llama/llama-server.exe", "--model", location, "--host", "127.0.0.1",
            "--port", str(port), "--ctx-size", str(CONTEXT), "--threads", "4", "--n-gpu-layers", "0",
            "--parallel", "1", "--alias", "qwen2.5-0.5b-acx"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8119)
    parser.add_argument("--root", type=Path, default=Path(".runtime/phase3"))
    args = parser.parse_args()
    raise SystemExit(subprocess.call(model_command(args.root.resolve(), args.port)))


if __name__ == "__main__":
    main()

