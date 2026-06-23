python
// src/report.py
"""Generate assessment reports from diagnostic results."""
import json
from datetime import datetime
from typing import Any, Dict, Optional

from jinja2 import Template

_MARKDOWN_TEMPLATE = """# RabbitMQ Health Report

**Generated**: {{ timestamp }}
**Target**: {{ target_host }}
**Virtual Host**: {{ vhost }}

---

## Summary

**Overall Status**: {{ overall_status }} {{ status_symbol }}

| Status | Count |
|--------|-------|
| Healthy | {{ counts.healthy }} |
| Warning | {{ counts.warning }} |
| Critical | {{ counts.critical }} |
| Unknown | {{ counts.unknown }} |

---

{% for check in checks %}
## {{ check.name }}: {{ check.status }} {{ check.status_symbol }}

**Message**: {{ check.message }}

{% if check.details %}
### Details
{% for key, value in check.details.items() %}
- **{{ key }}**: {{ value }}
{% endfor %}
{% endif %}

{% if check.remediation %}
### Remediation
{{ check.remediation }}
{% endif %}

---

{% endfor %}
"""


def _get_status_symbol(status: str) -> str:
    """Return ASCII symbol for status."""
    symbols = {
        "healthy": "[OK]",
        "warning": "[WARN]",
        "critical": "[CRIT]",
        "unknown": "[UNKNOWN]",
    }
    return symbols.get(status, "[UNKNOWN]")


def _get_status_badge(status: str) -> str:
    """Return status badge for JSON output."""
    return status.upper()


def _build_remediation(check_name: str, status: str, details: Dict[str, Any]) -> Optional[str]:
    """Generate remediation hints for unhealthy checks."""
    if status == "healthy":
        return None

    remediations = {
        "cluster_health": {
            "warning": "Monitor the cluster closely. Check network connectivity between nodes.",
            "critical": "Immediate attention required. Verify all cluster nodes are running and network is stable.",
        },
        "queue_stats": {
            "warning": "Queue depth is elevated. Consider scaling consumers or implementing message TTL.",
            "critical": "Queue depth critically high. Immediate action needed: add consumers, enable DLX, or purge expired messages.",
        },
        "memory_usage": {
            "warning": "Memory usage is high. Review queue memory limits and message sizes.",
            "critical": "Memory threshold exceeded. Configure memory limits and review message storage.",
        },
        "consumer_analysis": {
            "warning": "Some queues have no consumers. Messages may accumulate.",
            "critical": "Critical queues have no consumers. Messages will be undelivered.",
        },
        "exchange_routing": {
            "warning": "Some exchanges have no bindings. Messages may be discarded.",
            "critical": "Critical exchanges are not routing messages. Verify routing keys and bindings.",
        },
        "permissions_audit": {
            "warning": "Some users have excessive permissions. Apply least-privilege principle.",
            "critical": "Security risk detected. Review and restrict user permissions immediately.",
        },
    }

    if check_name in remediations and status in remediations[check_name]:
        return remediations[check_name][status]
    return "Review the details and address the issues identified in this check."


def generate_report(
    results: Dict[str, Any], format: str = "markdown", output_path: Optional[str] = None
) -> str:
    """Generate a formatted report from diagnostic results.

    Args:
        results: Diagnostic results dictionary with 'status' and 'checks' keys.
        format: Output format - 'markdown' or 'json'.
        output_path: Optional path to write the report file.

    Returns:
        The formatted report string.
    """
    if format == "json":
        report = _generate_json_report(results)
    else:
        report = _generate_markdown_report(results)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report)

    return report


def _generate_markdown_report(results: Dict[str, Any]) -> str:
    """Generate a Markdown-formatted report."""
    checks = results.get("checks", [])
    overall = results.get("status", "unknown")

    counts = {"healthy": 0, "warning": 0, "critical": 0, "unknown": 0}
    for check in checks:
        status = check.get("status", "unknown")
        counts[status] = counts.get(status, 0) + 1

    processed_checks = []
    for check in checks:
        status = check.get("status", "unknown")
        processed = {
            "name": check.get("name", "Unknown Check"),
            "status": status,
            "status_symbol": _get_status_symbol(status),
            "message": check.get("message", "No message"),
            "details": check.get("details", {}),
            "remediation": _build_remediation(check.get("name", ""), status, check.get("details", {})),
        }
        processed_checks.append(processed)

    template = Template(_MARKDOWN_TEMPLATE)
    report = template.render(
        timestamp=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        target_host=results.get("target_host", "localhost"),
        vhost=results.get("vhost", "/"),
        overall_status=overall.upper(),
        status_symbol=_get_status_symbol(overall),
        counts=counts,
        checks=processed_checks,
    )

    return report


def _generate_json_report(results: Dict[str, Any]) -> str:
    """Generate a JSON-formatted report."""
    output = {
        "generated": datetime.utcnow().isoformat() + "Z",
        "target_host": results.get("target_host", "localhost"),
        "vhost": results.get("vhost", "/"),
        "overall_status": results.get("status", "unknown"),
        "summary": {
            "total_checks": len(results.get("checks", [])),
        },
        "checks": [],
    }

    counts = {"healthy": 0, "warning": 0, "critical": 0, "unknown": 0}
    for check in results.get("checks", []):
        status = check.get("status", "unknown")
        counts[status] = counts.get(status, 0) + 1

        processed = {
            "name": check.get("name", "Unknown"),
            "status": _get_status_badge(status),
            "message": check.get("message", ""),
            "details": check.get("details", {}),
        }
        status_lower = status.lower()
        if status_lower in ("healthy", "warning", "critical", "unknown"):
            processed["remediation"] = _build_remediation(check.get("name", ""), status_lower, check.get("details", {}))
        output["checks"].append(processed)

    output["summary"]["by_status"] = counts

    return json.dumps(output, indent=2)
