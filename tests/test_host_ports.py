"""Host-side port mappings and the host-side URLs that depend on them."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPOSE = (ROOT / "docker-compose.yml").read_text()


def test_compose_host_ports_are_overridable_with_new_defaults():
    expected = [
        ("OG_GRAFANA_PORT", "3030", "3000"),
        ("OG_LOKI_PORT", "3130", "3100"),
        ("OG_PROMETHEUS_PORT", "9095", "9090"),
        ("OG_EXPORTER_PORT", "8085", "8080"),
    ]
    for var, host, container in expected:
        assert f'"127.0.0.1:${{{var}:-{host}}}:{container}"' in COMPOSE


def test_export_script_default_grafana_url_matches_host_port():
    script = (ROOT / "scripts" / "export-dashboards.sh").read_text()
    assert "${GRAFANA_URL:-http://localhost:3030}" in script
    assert not re.search(r"localhost:3000", script)
