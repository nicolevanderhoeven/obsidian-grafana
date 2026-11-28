"""Host-side port mappings and the host-side URLs that depend on them."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

PORT_VARS = {
    "grafana": ("OG_GRAFANA_PORT", 3030, 3000),
    "loki": ("OG_LOKI_PORT", 3130, 3100),
    "prometheus": ("OG_PROMETHEUS_PORT", 9095, 9090),
    "metrics-exporter": ("OG_EXPORTER_PORT", 8085, 8080),
}


def _compose_ports(overrides=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("OG_")}
    env.update(GRAFANA_PASSWORD="x", VAULT_PATH="/tmp")
    env.update(overrides or {})
    out = subprocess.run(
        ["docker", "compose", "config", "--format", "json"],
        cwd=ROOT, env=env, capture_output=True, text=True, check=True,
    ).stdout
    services = json.loads(out)["services"]
    return {
        name: {
            int(p["target"]): (int(p["published"]), p.get("host_ip"))
            for p in svc.get("ports", [])
        }
        for name, svc in services.items()
    }


needs_compose = pytest.mark.skipif(
    shutil.which("docker") is None
    or subprocess.run(
        ["docker", "compose", "version"], capture_output=True
    ).returncode != 0,
    reason="docker compose not available",
)


@needs_compose
def test_compose_host_ports_default_to_new_numbers_on_loopback():
    ports = _compose_ports()
    for svc, (_, host, container) in PORT_VARS.items():
        assert ports[svc][container] == (host, "127.0.0.1")


@needs_compose
def test_compose_host_ports_honour_overrides():
    overrides = {var: str(40000 + i) for i, (var, _, _) in enumerate(PORT_VARS.values())}
    ports = _compose_ports(overrides)
    for i, (svc, (_, _, container)) in enumerate(PORT_VARS.items()):
        assert ports[svc][container][0] == 40000 + i


@pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")
def test_export_script_default_grafana_url_uses_new_port():
    env = {k: v for k, v in os.environ.items() if k != "GRAFANA_URL"}
    res = subprocess.run(
        ["bash", str(ROOT / "scripts" / "export-dashboards.sh")],
        env=env, capture_output=True, text=True,
    )
    assert "http://localhost:3030" in res.stderr
    assert "localhost:3000" not in res.stderr
