python
// scripts/health_check.py
#!/usr/bin/env python3
"""RabbitMQ health check script — main entry point."""
import argparse
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.diagnostics import run_diagnostics
from src.report import generate_report


def _resolve_env(value: Any) -> Any:
    """Resolve environment variable placeholders in a value.

    Supports ${VAR:-default} and ${VAR} syntax.

    Args:
        value: String value potentially containing env var placeholders.

    Returns:
        Value with environment variables substituted.
    """
    if not isinstance(value, str):
        return value

    pattern = re.compile(r"\$\{([^}:]+)(?::-([^}]*))?\}")

    def replacer(match: re.Match) -> str:
        var_name = match.group(1)
        default = match.group(2) if match.group(2) is not None else ""
        return os.environ.get(var_name, default)

    resolved = pattern.sub(replacer, value)

    if resolved in ("true", "false"):
        return resolved == "true"
    if resolved.isdigit():
        return int(resolved)
    return resolved


def _resolve_config_env(config: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively resolve environment variable placeholders in config.

    Args:
        config: Configuration dictionary.

    Returns:
        Configuration with all env var placeholders resolved.
    """
    resolved = {}
    for key, value in config.items():
        if isinstance(value, dict):
            resolved[key] = _resolve_config_env(value)
        elif isinstance(value, list):
            resolved[key] = [_resolve_env(item) for item in value]
        else:
            resolved[key] = _resolve_env(value)
    return resolved


def _load_config(config_path: str) -> Dict[str, Any]:
    """Load and resolve configuration from YAML file.

    Args:
        config_path: Path to the YAML configuration file.

    Returns:
        Resolved configuration dictionary.
    """
    with open(config_path, "r", encoding="utf-8") as f:
        raw_config = yaml.safe_load(f)
    return _resolve_config_env(raw_config)


def main() -> int:
    """Run health checks and generate report.

    Returns:
        Exit code: 0 if healthy, 1 otherwise.
    """
    parser = argparse.ArgumentParser(
        description="RabbitMQ health check script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to configuration file (default: config.yaml)",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument(
        "--output",
        help="Path to write report file (optional)",
    )

    args = parser.parse_args()

    try:
        config = _load_config(args.config)
    except FileNotFoundError:
        error_msg = f"Configuration file not found: {args.config}"
        print(f"[CRIT] {error_msg}", file=sys.stderr)
        sys.exit(1)
    except yaml.YAMLError as e:
        error_msg = f"Failed to parse configuration file: {e}"
        print(f"[CRIT] {error_msg}", file=sys.stderr)
        sys.exit(1)

    try:
        results = run_diagnostics(config)
    except Exception as e:
        error_msg = f"Diagnostics failed: {e}"
        print(f"[CRIT] {error_msg}", file=sys.stderr)
        report_content = generate_report(
            {
                "status": "critical",
                "checks": [],
                "target_host": config.get("rabbitmq", {}).get("host", "unknown"),
                "vhost": config.get("rabbitmq", {}).get("vhost", "/"),
                "error": str(e),
            },
            format=args.format,
        )
        print(report_content)
        sys.exit(1)

    try:
        report_content = generate_report(
            results,
            format=args.format,
            output_path=args.output,
        )
        print(report_content)
    except Exception as e:
        error_msg = f"Failed to generate report: {e}"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        print(results)
        sys.exit(1)

    overall_status = results.get("status", "unknown")
    if overall_status == "healthy":
        return 0
    else:
        return 1


if __name__ == "__main__":
    sys.exit(main())

