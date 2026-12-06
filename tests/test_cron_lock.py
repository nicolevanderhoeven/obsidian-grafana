"""Overlapping cron runs: one executes, the other skips (scripts/cron-parse.sh, cron-index.sh)."""

import shutil
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ENV = {"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"}
SCRIPTS = [("cron-parse.sh", "cron-parse", "obsidian_parser.log"), ("cron-index.sh", "cron-index", "vault_index.log")]


def make_install(tmp_path, script):
    (tmp_path / "scripts").mkdir()
    for name in (script, "lib-lock.sh"):
        shutil.copy(ROOT / "scripts" / name, tmp_path / "scripts" / name)
    py = tmp_path / ".venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    # Slow stub: records each execution, then lingers so a second run overlaps it.
    py.write_text(f'#!/usr/bin/env bash\necho started >> "{tmp_path}/runs"\nsleep 2\n')
    py.chmod(0o755)
    return tmp_path


def start(install, script):
    return subprocess.Popen(["bash", str(install / "scripts" / script)], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


@pytest.mark.parametrize("script,name,log", SCRIPTS)
def test_overlapping_runs_one_executes_one_skips(tmp_path, script, name, log):
    install = make_install(tmp_path, script)
    first = start(install, script)
    for _ in range(50):  # wait until the first run holds the lock
        if (install / "logs" / f"{name}.lock" / "pid").exists():
            break
        time.sleep(0.1)
    second = start(install, script)
    assert second.wait(timeout=10) == 0  # skipped runs exit 0, quickly
    assert first.poll() is None  # first is still running when the second skipped
    assert first.wait(timeout=10) == 0
    assert (install / "runs").read_text().count("started") == 1
    text = (install / "logs" / log).read_text()
    assert text.count("previous run still in progress") == 1
    assert not (install / "logs" / f"{name}.lock").exists()  # released on exit


@pytest.mark.parametrize("script,name,log", SCRIPTS)
def test_stale_lock_from_dead_pid_is_recovered(tmp_path, script, name, log):
    install = make_install(tmp_path, script)
    dead = subprocess.Popen(["true"])
    dead.wait()
    lock = install / "logs" / f"{name}.lock"
    lock.mkdir(parents=True)
    (lock / "pid").write_text(str(dead.pid))
    assert start(install, script).wait(timeout=10) == 0
    assert (install / "runs").read_text().count("started") == 1
    assert not lock.exists()
