# Sourced by the cron scripts: a non-blocking, per-script run lock.
# macOS has no flock(1), so the lock is an atomic `mkdir` of "$LOG_DIR/<name>.lock" with
# the holder's PID written inside. If the previous run is still going, acquire_lock returns 1
# and the caller logs one line and exits 0 (so cron runs never pile up). A lock whose
# recorded PID is no longer running (crash, kill -9, reboot) is stale and is taken over.
#
#   acquire_lock <name> <log-file>   -> 0 acquired (released by an EXIT trap), 1 already running

acquire_lock() {
  local name="$1" log="$2"
  LOCK_DIR="${LOG_DIR}/${name}.lock"
  local pid stale

  if ! mkdir "$LOCK_DIR" 2>/dev/null; then
    pid="$(cat "${LOCK_DIR}/pid" 2>/dev/null || true)"
    # An empty pid file means the holder is between mkdir and writing its PID: treat as held.
    if [ -z "$pid" ] || kill -0 "$pid" 2>/dev/null; then
      printf '%s: previous run still in progress (pid %s); skipping this run\n' "$name" "${pid:-unknown}" >> "$log"
      return 1
    fi
    # Stale: move it aside atomically (only one racing run wins the mv), then retry once.
    stale="${LOCK_DIR}.stale.$$"
    mv "$LOCK_DIR" "$stale" 2>/dev/null && rm -rf "$stale"
    if ! mkdir "$LOCK_DIR" 2>/dev/null; then
      printf '%s: another run took the lock; skipping this run\n' "$name" >> "$log"
      return 1
    fi
  fi
  echo "$$" > "${LOCK_DIR}/pid"
  trap 'rm -rf "$LOCK_DIR"' EXIT
  trap 'exit 143' TERM
  trap 'exit 130' INT
  return 0
}
