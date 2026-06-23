# Phase 3: Architecture

## Phase Goal
Design the system architecture including API, data flow, and integrations.

## Files to Create

```file:scripts/health_check.py
"""RabbitMQ health check script — main entry point."""
import sys
import yaml
import json
from src.diagnostics import run_diagnostics
from src.report import generate_report

def main():
    config = yaml.safe_load(open('config.yaml'))
    results = run_diagnostics(config)
    generate_report(results, format='markdown')
    return 0 if results['status'] == 'healthy' else 1

if __name__ == '__main__':
    sys.exit(main())
```

```file:src/__init__.py
"""RabbitMQ consulting tools package."""
```

```file:src/diagnostics.py
"""Run RabbitMQ diagnostics (cluster, queues, memory, consumers)."""
import pika
import yaml
from typing import Dict, Any

def run_diagnostics(config: Dict[str, Any]) -> Dict[str, Any]:
    """Execute full diagnostic suite against RabbitMQ node(s)."""
    results = {'status': 'unknown', 'checks': []}
    # TODO: implement diagnostic checks
    return results
```

```file:src/report.py
"""Generate assessment reports from diagnostic results."""
import json
from typing import Dict, Any

def generate_report(results: Dict[str, Any], format: str = 'markdown') -> str:
    """Generate a formatted report from diagnostic results."""
    if format == 'markdown':
        return json.dumps(results, indent=2)  # placeholder
    return str(results)
```

```file:config.yaml
# RabbitMQ connection configuration
rabbitmq:
  host: localhost
  port: 5672
  management_port: 15672
  username: guest
  password: guest
  vhost: /

checks:
  - cluster_health
  - queue_stats
  - memory_usage
  - consumer_analysis
  - exchange_routing
  - permissions_audit
```

## Done When
- scripts/health_check.py runs: python scripts/health_check.py
- config.yaml is populated with target RabbitMQ connection details
