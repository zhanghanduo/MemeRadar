#!/usr/bin/env bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

run_cmd() {
  if command -v uv >/dev/null 2>&1; then
    uv run python meme_ingestor/digest_cli.py "$@"
  else
    python3 meme_ingestor/digest_cli.py "$@"
  fi
}

run_cmd "$@"
