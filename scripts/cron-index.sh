#!/usr/bin/env bash
# Cron entry point: regenerate the OpenClaw vault index using the repo's virtualenv.
set -u

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${REPO_DIR}/logs"
INDEX_LOG="${LOG_DIR}/vault_index.log"
PYTHON="${REPO_DIR}/.venv/bin/python"

mkdir -p "$LOG_DIR"
cd "$REPO_DIR" || exit 1

# Skip (exit 0) if the previous run is still going; see scripts/lib-lock.sh.
# shellcheck source=lib-lock.sh
. "${REPO_DIR}/scripts/lib-lock.sh"
acquire_lock cron-index "$INDEX_LOG" || exit 0

if [ ! -x "$PYTHON" ]; then
  echo "cron-index: ${PYTHON} not found; run ./setup.sh first" >> "$INDEX_LOG"
  exit 1
fi

# No exec: the shell must stay alive to release the lock on exit.
"$PYTHON" -m obsidian_grafana.export_vault_index >> "$INDEX_LOG" 2>&1
